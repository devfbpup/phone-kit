# The list of commands ("/") by typing, in a chat that AndCode has open too. Then /clear: both go on in the new chat.
W=56; . "$(dirname "$0")/app.sh" slash 27
app new; write 'say hello'; got '"type": *"result"' 1 20
room; see 'CTRL+F' 15; t0=$(ms); type '/'; see 'Getting the commands' 5; see ' /clear' 20; echo "list after $(($(ms) - t0)) ms"; sleep .3; shot "/"
type 'mo'; sleep .5; shot '/mo'; tx send-keys -t r Enter; sleep .6; shot '/mo ENTER'; type 'h'; sleep .4; tx send-keys -t r Enter; sleep .3; tx send-keys -t r Enter; see 'Set model' 10; sleep .5; shot '/model haiku'
type '/context' Enter; see 'Context Usage\|tokens' 10; sleep .5; shot "/context"
type '/clear' Enter; see 'This is a new chat' 10; sleep 1; shot "/clear"; type 'remember this' Enter; got 'remember this' 1 12; sleep 1; shot "after /clear"; show | tail -5; echo "processes:"; procs2() { ps -o pid,args | grep -E 'claude --(print|resume|session)' | grep "$T\|$SID\|0000-4000" | grep -v grep | cut -c1-90; }; procs2; ls $HOME/.claude/projects/*/ ; ls $HOME/.config/andchat; tx ls
write 'from andcode'; see 'from andcode' 10; sleep 1.5; shot "written in AndCode"
type '/status' Enter; see 'Version' 15; sleep 1; shot "/status in its own screen"
clean_up
