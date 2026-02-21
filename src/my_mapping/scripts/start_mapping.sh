#!/bin/bash

# --- CONFIGURATION ---
SESSION="mapping_mission"

# 1. YOUR CUSTOM FUNCTION (Must be in .bashrc)
# We just call the name of the function.
SIM_CMD="launch_isaac_safe" 

# 2. YOUR WAREHOUSE FILE (Absolute Path)
# Since we are calling the raw simulator, we just pass the path directly.
WAREHOUSE_USD="/home/gvp/Documents/USD/warehouse_clock_fixed.usd"

# 3. ENVIRONMENT SETUP
# We must source .bashrc to find your 'launch_isaac_safe' function.
# We also enable alias expansion so the script can see it.
SETUP_ENV="source ~/.bashrc && shopt -s expand_aliases && load_ros"
# ---------------------

# 1. Create the session
tmux new-session -d -s $SESSION

# 2. WINDOW 0: THE SIMULATOR (Clean Env)
tmux rename-window 'Simulator'
# We set up the environment, then run your safe launcher with the file path.
# Note: "play_sim_on_start" won't work here because we aren't using the ROS launcher.
# You will likely have to press PLAY manually in the Sim window.
tmux send-keys -t $SESSION:0 "$SETUP_ENV" C-m
tmux send-keys -t $SESSION:0 "$SIM_CMD $WAREHOUSE_USD" C-m

# 3. WINDOW 1: THE ROBOT BRAIN (ROS Env)
tmux new-window -t $SESSION:1 -n 'Brain'
tmux split-window -v
tmux split-window -h

# Pane 1.0 (Top): Master Launch
# This pane KEEPS ROS because we source it explicitly.
tmux send-keys -t $SESSION:1.0 "$SETUP_ENV" C-m
tmux send-keys -t $SESSION:1.0 'ros2 launch /home/gvp/ros2_ws/src/my_mapping/launch/master_mapping.launch.py' C-m

# Pane 1.2 (Bottom Right): Teleop
tmux send-keys -t $SESSION:1.2 "$SETUP_ENV" C-m
tmux send-keys -t $SESSION:1.2 'ros2 run teleop_twist_keyboard teleop_twist_keyboard' C-m

# Pane 1.1 (Bottom Left): Save Map
tmux send-keys -t $SESSION:1.1 "$SETUP_ENV" C-m
tmux send-keys -t $SESSION:1.1 'echo "Ready. When done, run: ros2 run nav2_map_server map_saver_cli -f /home/gvp/my_final_map"' C-m

# 4. Select Window 0 first, then attach
tmux select-window -t $SESSION:0
tmux attach -t $SESSION


