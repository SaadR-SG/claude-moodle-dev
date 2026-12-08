# Record the README demo GIF:  vhs docs/demo/demo.tape
# Needs: vhs (brew install vhs), claude CLI logged in, moodle-dev plugin installed.
# Run from an empty scratch directory containing a Moodle checkout, or adjust the prompt.

Output docs/demo/demo.gif
Set FontSize 16
Set Width 1280
Set Height 720
Set Theme "Catppuccin Mocha"
Set TypingSpeed 40ms

Type "claude"
Enter
Sleep 4s
Type "/moodle-new-plugin local feedbackbox — users submit feedback, managers review it"
Enter
Sleep 60s
Type "/moodle-marketplace-check local/feedbackbox"
Enter
Sleep 45s
Ctrl+C
Ctrl+C
