#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    printf("%ld\n", (long)getpid());
    fflush(stdout);
    for (int mode = 0; mode < 3; ++mode) {
        pid_t child = fork();
        if (child < 0)
            return 1;
        if (!child) {
            if (!mode)
                return 0;
            execl(mode == 1 ? "/usr/bin/true" : "./absent", "helper", (char *)NULL);
            _exit(mode == 2 ? 0 : 1);
        }
        int status;
        if (waitpid(child, &status, 0) != child || status)
            return 1;
        printf("%ld\n", (long)child);
        fflush(stdout);
    }
    return 0;
}
