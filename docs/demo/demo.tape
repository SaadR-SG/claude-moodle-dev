# Record the README demo:  vhs docs/demo/demo.tape
#
# Needs vhs (brew install vhs), the claude CLI logged in, and this repo checked out.
# Before recording:
#   mkdir -p ~/moodle-demo/public/local
#   put a public/version.php with $branch = '503' in it (any 5.3 site's file works)
#   run `claude` once in ~/moodle-demo and accept the folder-trust prompt
#   (in the recording its default answer, "No, exit", would end the session)
# If you record from inside another Claude Code session, unset its CLAUDE* env vars first.
#
# The raw recording is ~9 minutes, mostly waiting. docs/demo/demo.gif was made from
# demo.mp4 by cutting the idle stretches (ffmpeg freezedetect, then trim + concat),
# at 10 fps, 1000 px wide.

Output docs/demo/demo.mp4
Set Shell "bash"
Set FontSize 16
Set Width 1280
Set Height 720
Set Theme "Catppuccin Mocha"
Set TypingSpeed 35ms

Hide
Type "cd ~/moodle-demo && export PS1='$ ' && clear"
Enter
Sleep 1s
Show

Sleep 1s
# --plugin-dir loads this checkout; auto mode so shell commands don't stop for approval.
Type "claude --plugin-dir $OLDPWD --permission-mode auto"
Enter
Sleep 15s
Type "/moodle-new-plugin local feedbackbox: users submit feedback, managers review it. Stores user data."
Enter
Sleep 300s
Type "/moodle-marketplace-check public/local/feedbackbox"
Enter
Sleep 240s
