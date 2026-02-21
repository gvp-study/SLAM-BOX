# 1. Start a new session named "mapping_mission"
tmux new-session -d -s mapping_mission

# 2. Split the window horizontally (Top/Bottom)
tmux split-window -v

# 3. Split the bottom pane vertically (Left/Right)
tmux split-window -h

# 4. Pane 0 (Top): Run the Master Launch file
tmux send-keys -t mapping_mission:0.0 'ros2 launch /home/gvp/master_mapping.launch.py' C-m

# 5. Pane 1 (Bottom Right): Start the Teleop Controller
tmux send-keys -t mapping_mission:0.2 'ros2 run teleop_twist_keyboard teleop_twist_keyboard' C-m

# 6. Pane 2 (Bottom Left): Leave empty for "Save Map" commands
tmux send-keys -t mapping_mission:0.1 'echo "Run map saver here!"' C-m

# 7. Attach to the session so you can see it
tmux attach -t mapping_mission
