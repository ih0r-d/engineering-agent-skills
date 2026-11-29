# Shell behavior and portability

## Interpreter and arguments

- Inspect the actual launcher. `sh script.sh` selects sh regardless of the shebang, and `source`
  uses the caller's shell. In POSIX sh use positional arguments with `set --` and `"$@"`. Use Bash
  arrays only within the advertised Bash baseline. Check macOS system Bash 3.2 if supported before
  using associative arrays or `mapfile`.
- Quote expansions where the shell splits or globs them, including filenames and command
  substitutions used as arguments. Preserve deliberately applied globbing, such as `"$dir"/*.txt`,
  and handle no matches explicitly. Pass arguments as separate words and avoid building command
  lines by concatenation or `eval`. Check whitespace, wildcard characters, leading dashes and empty
  arguments. Use an option terminator where supported or anchor paths using absolute names or `./`.
- Confirm platform utilities as well as syntax. GNU and BSD behavior differs for `sed -i`, `stat`,
  `readlink -f` and other flags. Follow the supported platforms and prefer existing portable
  invocations over ad hoc detection layers.
- Process substitution (`<(...)`, `>(...)`), Bash-style arrays, `[[ ... ]]`, `mapfile`, and Bash's
  `read -d` are outside POSIX sh. Some other shells implement their own extensions. Check the
  interpreter and version before relying on them. The enclosing command's exit status does not
  necessarily include a process substitution producer's failure.

## Status, cleanup and filesystem effects

- Follow the status of the actual operation across `if`, `&&`, `||`, pipelines, substitutions, and
  shell functions. POSIX.1-2024 specifies `set -o pipefail`. Earlier editions did not require it and
  installed `sh` implementations can differ. Without it a pipeline reports the last command's
  status. With it the pipeline reports the rightmost nonzero status, or zero if every command
  succeeds, before applying any `!` inversion. Probe the actual launcher in a disposable shell and
  account for expected early consumer exits, such as `head` ending a pipeline. Use a supported way
  to capture the producer's status if the target lacks `pipefail`.
- Test error handling in its calling context. `errexit` has conditional exceptions and
  shell-specific behavior in substitutions. In Bash, `local value=$(command)` reports the
  declaration's status. Separate declaration from assignment and handle the command outcome at the
  failing operation. `set -u` is useful when unset variables are mistakes. Handle valid unset or
  empty values according to the interface.
- Check that destructive paths are nonempty, resolve to the expected scope, exclude root or shared
  data, and stay safe around symlinks. Quote operands. Quoting alone leaves `"$dir/"*` pointed at
  root when `dir` is empty. Ensure a failed `cd` aborts work before invoking relative cleanup. Work
  in a generated fixture when verifying these paths.
- Create temporary storage with a supported `mktemp` form and check creation before registering
  cleanup. Register a trap early and arrange for it to read the actual owned path. Trace normal
  exit, failure and signals. Preserve the meaningful status when cleanup runs and avoid printing
  credentials with xtrace or from environment dumps.

Sources.
[POSIX.1-2024 shell command language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html)
· [Austin Group change record](https://www.austingroupbugs.net/view.php?id=789) ·
[Bash process substitution](https://www.gnu.org/software/bash/manual/html_node/Process-Substitution.html)
