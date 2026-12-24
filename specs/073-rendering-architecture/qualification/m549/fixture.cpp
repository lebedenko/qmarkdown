#include "hl/listeners.hpp"
#include <cassert>
#include <cstdio>
#include <string_view>
#include <sys/wait.h>
#include <thread>
#include <vector>

using namespace Trace549;

int main(int argc, char **argv) {
  assert(argc == 3);
  auto &r = recorder549();
  auto mode = std::string_view(argv[1]);
  auto path = argv[2];
  auto &pool = Withdrawal::pool;
  if (mode == "listeners") {
    auto hold = pool.acquire(&r, 8, 1);
    assert(hold && !pool.acquire(&r, 9, 1));
    auto stale = pool.acquire(&pool, 9, 1);
    assert(stale && pool.release(stale, &pool));
    for (unsigned n = 0; n < 8190; ++n) {
      auto t = pool.acquire(&pool, 9, 1);
      assert(t && t->generation == n + 3);
      if (!n)
        assert(!pool.release(stale, &pool) && !pool.release(t, &r));
      assert(pool.release(t, &pool));
    }
    assert(!pool.acquire(&pool, 9, 1) && pool.release(hold, &r));
    printf("%zu %zu %zu\n", sizeof(Recorder) - sizeof(r.slots),
           sizeof(pool) + sizeof(Withdrawal::early) + sizeof(Withdrawal::late),
           sizeof(Withdrawal::Ticket));
    return 0;
  }
  if (mode == "concurrent") {
    for (unsigned i = 1; i <= 1024; i++)
      assert(pool.acquire(reinterpret_cast<void *>(uintptr_t(i)), 1, 1));
    assert(!pool.acquire(&pool, 1, 1));
    return 0;
  }
  if (mode == "pid") {
    pid_t child = fork();
    assert(child >= 0);
    if (!child) {
      T542("PEER", 1);
      _exit(r.lanes[0].failed && !r.lanes[0].published ? 0 : 1);
    }
    int status;
    assert(waitpid(child, &status, 0) == child && status == 0);
    return 0;
  }
  if (mode == "thread")
    std::thread([] { T542("PEER", 1); }).join();
  else if (mode == "contention") {
    std::atomic<unsigned> ready{};
    auto write = [&] {
      ++ready;
      while (ready < 2) {
      }
      W542("WORK", 1);
    };
    std::thread a(write), b(write);
    a.join();
    b.join();
    assert(r.lanes[1].attempted == 2 && r.lanes[1].failed);
  } else if (mode == "hole") {
    T542("PEER", 1);
    r.slots[0].published = 0;
  } else if (mode == "incomplete") {
    T542("PEER", 1);
    ++r.lanes[0].attempted;
  } else if (mode == "feed") {
    std::vector<Slot> worker;
    Slot slot;
    while (fread(&slot, 1, 64, stdin) == 64) {
      if (slot.published)
        worker.push_back(slot);
      else
        r.put(false, slot.op, slot.fields, 7);
    }
    std::thread([&] {
      for (auto &s : worker)
        r.put(true, s.op, s.fields, 7);
    }).join();
    return r.finish(path) ? 0 : 1;
  } else {
    assert(mode == "boundary" || mode == "dispatch" || mode == "worker");
    for (unsigned i = 0; i < r.dispatch + (mode == "dispatch"); ++i)
      T542("DRAW", i);
    std::thread([&] {
      for (unsigned i = 0; i < r.worker + (mode == "worker"); ++i)
        W542("WORK", i);
    }).join();
    for (unsigned w = 0; w < 2; ++w) {
      unsigned limit = w ? r.worker : r.dispatch;
      auto &lane = r.lanes[w];
      assert(lane.published == limit && lane.attempted == limit + lane.failed);
      assert(r.slots[w ? r.dispatch : 0].fields[0] == 0);
    }
    if (mode == "boundary") {
      assert(r.finish(path) && !r.finish(path));
      T542("DRAW", 2);
      assert(r.lanes[0].attempted == r.dispatch);
      return 0;
    }
  }
  assert(!r.finish(path));
}
