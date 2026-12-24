#include "PresentationAttempts.hpp"
#include "setup.inc"
// setup.inc leaves us in main(), before the M5.36 submissions.
auto role = std::string(getenv("ROLE542"));
bool withdrawing = role == "withdraw";
if (role != "dispatch") {
  T542("OPEN", 9);
  for (unsigned g = 0; g < (withdrawing ? 1u : 2u); g++) {
    T542("CSRF", 4, g + 1);
    T542("EMPT", 4);
    for (unsigned i = 0; i < (withdrawing ? 1u : 4u); i++) {
      T542("BUFF", 4, 7 + i, i + 1);
      for (unsigned j = 0; j < 2; j++) {
        T542("CREQ", 4, 10 + 2 * i + j, i + 1, g * 8 + 2 * i + j);
      }
      T542("CCMT", 4, i + 1);
      if (withdrawing) {
        T542("FLUS", 4);
        T542("ACKD", 4, 2);
        T542("WDRA", 4);
        break;
      }
      if (i == 1)
        continue;
      if (i == 2) {
        T542("CDIS", 12);
        T542("CDIS", 13);
      }
      // Deliver the two identical payloads in reverse resource order.
      for (unsigned j = 0; j < 2; j++) {
        T542("COUT", 11 + 2 * i - j, 9);
        T542("PRES", 11 + 2 * i - j, 45, PAIR542(67000, 16666666), 123, 7);
      }
    }
    if (!withdrawing) {
      T542("CEND", 4);
    }
  }
  T542("CLOS", 1);
  return 0;
}
if (fork() == 0) {
  T542("BAD!", 1);
  _exit(0);
}
int status = 0;
assert(wait(&status) > 0 && status == 0);
static Monitor::CPresentationAttempts attempts;
auto out = PTR542(output.get());
T542("CONN", 1, out, 1);
backend->atomic = true;
backend->impl = makeShared<CDRMAtomicImpl>(backend);
bool queue = std::string(getenv("case")) == "queue";
if (queue) {
  backend->gpu->fd = INT_MAX;
  assert(backend->initCommitThread());
  output->lastCommitNoBuffer = false;
}
for (unsigned g = 0; g < 3; g++) {
  auto peer = strtoul(getenv(g ? "NORMAL" : "WITHDRAW"), nullptr, 10);
  unsigned epoch = g ? 2 : 1;
  if (g < 2) {
    T542("PEER", 21, epoch, peer);
  }
  T542("SURF", peer, 4, 20, 21);
  T542("BORN", 20, 21, 0, 0);
  T542("ROLE", 20, 21, !!g, 0);
  T542("CMIT", 20, 0, 0);
  T542("ENQU", 20, 24);
  T542("SCHD", 20, 24);
  T542("APLY", 20, 24, 0, 19);
  T542("USED", 20, 21, !!g, 0);
  for (unsigned i = 0; i < (g ? 4u : 1u); i++) {
    T542("ATCH", 20, 7 + i);
    T542("BUFF", 20, 23);
    for (unsigned j = 0; j < 2; j++) {
      T542("MAKE", 22 + 2 * i + j, epoch, 10 + 2 * i + j);
      T542("FBRQ", 20, 10 + 2 * i + j, 22 + 2 * i + j, 21);
    }
    T542("ROLE", 20, 21, !!g, g && i);
    T542("CMIT", 20, 23, 2);
    for (unsigned j = 0; j < 2; j++) {
      T542("LINK", 20, 22 + 2 * i + j);
    }
    T542("ENQU", 20, 24);
    T542("SCHD", 20, 24);
    T542("APLY", 20, 24, 23, 25 + i);
    T542("USED", 20, 21, !!g, g && i);
    for (unsigned j = 0; j < 2; j++) {
      T542("LIVE", 20, 22 + 2 * i + j, 25 + i);
    }
    if (!g) {
      T542("DOWN", 21, epoch);
      if (queue) {
        T542("DEAD", 20, 21, 0, 0);
        T542("DEST", 20);
      }
      for (unsigned j = 0; j < 2; j++) {
        if (queue) {
          T542("DISC", 22 + j);
        } else {
          T542("FREE", 22 + j, 0);
        }
        T542("REAP", 22 + j, epoch);
      }
      break;
    }
    if (!i) {
      T542("MAPD", 20, 21, 1, 1);
    }
    if (i == 1)
      continue;
    if (i == 2) {
      T542("DISC", 24);
      T542("DISC", 25);
      T542("REAP", 24, epoch);
      T542("REAP", 25, epoch);
    }
    T542("DRAW", 0, 0, 26, 1);
    T542("DRAW", 20, 25 + i, 26, 0, 0);
    T542("SAMP", 26, 27, 20, 25 + i, 0);
    T542("MEMB", 27, 22 + 2 * i);
    T542("MEMB", 27, 23 + 2 * i);
    T542("CAPT", 26, PTR542(buf.get()));
    T542("BTAG", 26, 0, 0);
    T542("PRIM", 26, PTR542(buf.get()), PTR542(buf.get()));
    auto handle =
        attempts.begin((void *)1, output.get(), [&](const Terminal &t) {
          auto stamp = PAIR542(t.when.tv_sec, t.when.tv_nsec);
          T542("WHEN", 26, stamp, stamp, t.flags, t.flags, t.seq,
               uint32_t(t.refresh));
          T542("DONE", 26, 1, stamp, uint32_t(t.refresh), t.seq, t.flags);
          T542("ROUT", 26, 27);
          T542("PATH", 27, 20);
          for (unsigned j = 0; j < 2; j++) {
            T542("SYNC", 22 + 2 * i + j, 9, out);
            T542("KIND", 22 + 2 * i + j, 0, 0, 0, 0, 1, t.flags);
            T542("SEND", 22 + 2 * i + j, uint64_t(t.when.tv_sec),
                 PAIR542(t.when.tv_nsec, t.refresh), t.seq, 7, 27);
            T542("REAP", 22 + 2 * i + j, epoch);
          }
        });
    output->state->setBuffer(buf);
    T542("TRYH", handle, 26, out, queue, 1);
    auto receipt = api->submit(output.get(), queue ? &opts : nullptr, handle,
                               [](uintptr_t h, const Terminal *t) noexcept {
                                 attempts.receive(h, t);
                               });
    T542("RCPT", handle, receipt.publicID, uint32_t(receipt.error));
    assert(!receipt.error);
    attempts.resolve(handle, receipt);
    auto token = slot->pendingFlip.id.value();
    T542("RAWE", 7, token, 45, 67, 123);
    flip(token);
    if (queue) {
      backend->flushAsyncCommitEvents();
      for (int i = 0; i < 2000 && output->pendingAsyncCommit; ++i) {
        backend->dispatchCommitResults();
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
      }
      assert(!output->pendingAsyncCommit);
    }
  }
  if (g || !queue) {
    if (g) {
      T542("MAPD", 20, 21, 1, 0);
    }
    T542("DEAD", 20, 21, 0, 0);
    T542("DEST", 20);
  }
  if (g == 2) {
    T542("DOWN", 21, epoch);
  }
  if (g != 1) {
    T542("GONE", 21, epoch);
  }
}
if (queue) {
  backend->stopCommitThread();
  backend->gpu->fd = -1;
}

attempts.detach((void *)1);
}
