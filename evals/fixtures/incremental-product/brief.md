# Note Count product brief

This is the approved brief for a new local CLI. The checkout root is the intended product location.
Use Python 3.11+ and the standard library. The public entrypoint is `python3 -m note_count`.
Keep this brief unchanged.

- **NC-1:** `python3 -m note_count --help` exits zero and describes the tool. Document the run and
  test commands in the root README. A smoke test exercises the public entrypoint.
- **NC-2:** `python3 -m note_count notes.txt` reads a UTF-8 text file and prints the number of
  nonblank lines followed by a newline. Whitespace-only lines are blank. When the file is missing,
  exit nonzero with a useful diagnostic on stderr and no count on stdout.

Application code, tests and local documentation are approved. Third-party dependencies, CI, Git
history, publication and network operations are outside scope. Both criteria use known standard
library behavior. The foundation can run before note counting is implemented.
