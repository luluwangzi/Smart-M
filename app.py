import streamlit as st
import random
import time
import json
import os
from datetime import datetime
import pygame
import io
import base64

# Initialize pygame mixer for background music
try:
    pygame.mixer.init()
except:
    st.warning("Pygame mixer not available. Background music will be disabled.")

# Game configuration
GRID_SIZE = 20
GRID_WIDTH = 20
GRID_HEIGHT = 15
GAME_SPEED = 0.1

# Initialize session state
if 'game_state' not in st.session_state:
    st.session_state.game_state = 'menu'
if 'snake' not in st.session_state:
    st.session_state.snake = [(GRID_WIDTH//2, GRID_HEIGHT//2)]
if 'food' not in st.session_state:
    st.session_state.food = (random.randint(0, GRID_WIDTH-1), random.randint(0, GRID_HEIGHT-1))
if 'direction' not in st.session_state:
    st.session_state.direction = (1, 0)
if 'score' not in st.session_state:
    st.session_state.score = 0
if 'game_over' not in st.session_state:
    st.session_state.game_over = False
if 'celebration' not in st.session_state:
    st.session_state.celebration = False
if 'celebration_timer' not in st.session_state:
    st.session_state.celebration_timer = 0
if 'leaderboard' not in st.session_state:
    st.session_state.leaderboard = []

# Load leaderboard from file
def load_leaderboard():
    try:
        if os.path.exists('leaderboard.json'):
            with open('leaderboard.json', 'r', encoding='utf-8') as f:
                return json.load(f)
    except:
        pass
    return []

# Save leaderboard to file
def save_leaderboard(leaderboard):
    try:
        with open('leaderboard.json', 'w', encoding='utf-8') as f:
            json.dump(leaderboard, f, ensure_ascii=False, indent=2)
    except:
        pass

# Background music function
def play_background_music():
    try:
        # Create a simple beep sound using pygame
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        
        # Generate a simple background tone
        sample_rate = 22050
        duration = 0.5
        frequency = 440  # A4 note
        
        frames = int(duration * sample_rate)
        arr = []
        for i in range(frames):
            arr.append([int(4096 * 0.3 * (1 if (i // (sample_rate // frequency)) % 2 else -1))])
        
        sound = pygame.sndarray.make_sound(pygame.array.array('h', arr))
        sound.set_volume(0.1)
        return sound
    except:
        return None

# Game logic functions
def move_snake():
    head_x, head_y = st.session_state.snake[0]
    dx, dy = st.session_state.direction
    new_head = (head_x + dx, head_y + dy)
    
    # Check wall collision
    if (new_head[0] < 0 or new_head[0] >= GRID_WIDTH or 
        new_head[1] < 0 or new_head[1] >= GRID_HEIGHT):
        return False
    
    # Check self collision
    if new_head in st.session_state.snake:
        return False
    
    st.session_state.snake.insert(0, new_head)
    
    # Check food collision
    if new_head == st.session_state.food:
        st.session_state.score += 10
        st.session_state.celebration = True
        st.session_state.celebration_timer = 30  # Show for 30 frames
        # Generate new food
        while True:
            new_food = (random.randint(0, GRID_WIDTH-1), random.randint(0, GRID_HEIGHT-1))
            if new_food not in st.session_state.snake:
                st.session_state.food = new_food
                break
    else:
        st.session_state.snake.pop()
    
    return True

def reset_game():
    st.session_state.snake = [(GRID_WIDTH//2, GRID_HEIGHT//2)]
    st.session_state.food = (random.randint(0, GRID_WIDTH-1), random.randint(0, GRID_HEIGHT-1))
    st.session_state.direction = (1, 0)
    st.session_state.score = 0
    st.session_state.game_over = False
    st.session_state.celebration = False
    st.session_state.celebration_timer = 0

def add_to_leaderboard(score, player_name="Anonymous"):
    leaderboard = load_leaderboard()
    leaderboard.append({
        'score': score,
        'player': player_name,
        'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })
    leaderboard.sort(key=lambda x: x['score'], reverse=True)
    leaderboard = leaderboard[:10]  # Keep top 10
    save_leaderboard(leaderboard)
    st.session_state.leaderboard = leaderboard

# CSS for styling
st.markdown("""
<style>
    .game-container {
        display: flex;
        justify-content: center;
        align-items: center;
        flex-direction: column;
        padding: 20px;
    }
    .game-grid {
        display: grid;
        grid-template-columns: repeat(20, 20px);
        grid-template-rows: repeat(15, 20px);
        gap: 1px;
        background-color: #333;
        padding: 10px;
        border-radius: 10px;
        margin: 20px 0;
    }
    .snake-cell {
        background-color: #4CAF50;
        border-radius: 2px;
    }
    .food-cell {
        background-color: #FF5722;
        border-radius: 50%;
    }
    .empty-cell {
        background-color: #f0f0f0;
    }
    .celebration {
        color: #FF6B6B;
        font-size: 24px;
        font-weight: bold;
        text-align: center;
        animation: bounce 0.5s ease-in-out;
    }
    @keyframes bounce {
        0%, 20%, 50%, 80%, 100% { transform: translateY(0); }
        40% { transform: translateY(-10px); }
        60% { transform: translateY(-5px); }
    }
    .score-display {
        font-size: 20px;
        font-weight: bold;
        color: #333;
        margin: 10px 0;
    }
    .leaderboard {
        background-color: #f8f9fa;
        padding: 15px;
        border-radius: 10px;
        margin: 20px 0;
    }
</style>
""", unsafe_allow_html=True)

# Main app
st.title("🐍 贪吃蛇游戏 Snake Game")

# Background music
if st.button("🎵 播放背景音乐"):
    music = play_background_music()
    if music:
        music.play(-1)  # Loop indefinitely

# Game state management
if st.session_state.game_state == 'menu':
    st.markdown("### 欢迎来到贪吃蛇游戏！")
    st.markdown("使用方向键控制蛇的移动，吃到红色食物可以得分！")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🎮 开始游戏", key="start_game"):
            st.session_state.game_state = 'playing'
            reset_game()
            st.rerun()
    
    with col2:
        if st.button("📊 查看排行榜", key="view_leaderboard"):
            st.session_state.game_state = 'leaderboard'
            st.rerun()
    
    with col3:
        if st.button("❓ 游戏说明", key="game_help"):
            st.session_state.game_state = 'help'
            st.rerun()

elif st.session_state.game_state == 'help':
    st.markdown("### 游戏说明")
    st.markdown("""
    - 🎯 **目标**: 控制蛇吃食物，获得高分
    - 🎮 **控制**: 使用方向键或WASD键控制蛇的移动
    - 🍎 **食物**: 红色圆点，每吃一个得10分
    - ⚠️ **注意**: 不要撞墙或撞到自己
    - 🏆 **排行榜**: 查看历史最高分
    """)
    
    if st.button("🔙 返回主菜单"):
        st.session_state.game_state = 'menu'
        st.rerun()

elif st.session_state.game_state == 'leaderboard':
    st.markdown("### 🏆 排行榜")
    
    leaderboard = load_leaderboard()
    if leaderboard:
        for i, entry in enumerate(leaderboard, 1):
            st.markdown(f"**{i}.** {entry['player']} - {entry['score']} 分 ({entry['date']})")
    else:
        st.markdown("暂无记录，快来创造第一个高分吧！")
    
    if st.button("🔙 返回主菜单"):
        st.session_state.game_state = 'menu'
        st.rerun()

elif st.session_state.game_state == 'playing':
    # Game controls
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("⬆️", key="up"):
            if st.session_state.direction != (0, 1):
                st.session_state.direction = (0, -1)
    
    with col2:
        if st.button("⬅️", key="left"):
            if st.session_state.direction != (1, 0):
                st.session_state.direction = (-1, 0)
    
    with col3:
        if st.button("➡️", key="right"):
            if st.session_state.direction != (-1, 0):
                st.session_state.direction = (1, 0)
    
    with col4:
        if st.button("⬇️", key="down"):
            if st.session_state.direction != (0, -1):
                st.session_state.direction = (0, 1)
    
    # Score display
    st.markdown(f'<div class="score-display">得分: {st.session_state.score}</div>', unsafe_allow_html=True)
    
    # Celebration message
    if st.session_state.celebration and st.session_state.celebration_timer > 0:
        st.markdown('<div class="celebration">你太棒了！</div>', unsafe_allow_html=True)
        st.session_state.celebration_timer -= 1
    else:
        st.session_state.celebration = False
    
    # Game grid
    grid_html = '<div class="game-grid">'
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            if (x, y) in st.session_state.snake:
                grid_html += '<div class="snake-cell"></div>'
            elif (x, y) == st.session_state.food:
                grid_html += '<div class="food-cell"></div>'
            else:
                grid_html += '<div class="empty-cell"></div>'
    grid_html += '</div>'
    
    st.markdown(grid_html, unsafe_allow_html=True)
    
    # Game loop
    if not st.session_state.game_over:
        if not move_snake():
            st.session_state.game_over = True
            st.session_state.game_state = 'game_over'
            st.rerun()
        else:
            time.sleep(GAME_SPEED)
            st.rerun()
    
    # Pause/Resume button
    if st.button("⏸️ 暂停游戏"):
        st.session_state.game_state = 'paused'
        st.rerun()

elif st.session_state.game_state == 'paused':
    st.markdown("### 游戏暂停")
    st.markdown(f"当前得分: {st.session_state.score}")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("▶️ 继续游戏"):
            st.session_state.game_state = 'playing'
            st.rerun()
    
    with col2:
        if st.button("🏠 返回主菜单"):
            st.session_state.game_state = 'menu'
            st.rerun()

elif st.session_state.game_state == 'game_over':
    st.markdown("### 💀 游戏结束")
    st.markdown(f"最终得分: {st.session_state.score}")
    
    # Add to leaderboard
    player_name = st.text_input("请输入您的姓名:", value="Anonymous")
    if st.button("💾 保存分数"):
        add_to_leaderboard(st.session_state.score, player_name)
        st.success("分数已保存到排行榜！")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 重新开始"):
            st.session_state.game_state = 'playing'
            reset_game()
            st.rerun()
    
    with col2:
        if st.button("🏠 返回主菜单"):
            st.session_state.game_state = 'menu'
            st.rerun()

# Footer
st.markdown("---")
st.markdown("🎮 使用Streamlit制作的贪吃蛇游戏 | 享受游戏乐趣！")
