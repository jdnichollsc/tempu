// One-key app: opens a fixed URL and exits. Stream decks on macOS cannot launch a custom URL scheme directly.
#include <unistd.h>
int main(void) { execl("/usr/bin/open", "open", URL, (char *)0); return 1; }
