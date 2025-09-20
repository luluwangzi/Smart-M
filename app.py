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

# Difficulty levels
DIFFICULTY_LEVELS = {
    '简单': 0.3,
    '中等': 0.2,
    '困难': 0.1
}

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
if 'difficulty' not in st.session_state:
    st.session_state.difficulty = '中等'
if 'game_speed' not in st.session_state:
    st.session_state.game_speed = DIFFICULTY_LEVELS['中等']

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

# Sound functions
def create_sound(frequency, duration, volume=0.3):
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        
        sample_rate = 22050
        frames = int(duration * sample_rate)
        arr = []
        for i in range(frames):
            arr.append([int(4096 * volume * (1 if (i // (sample_rate // frequency)) % 2 else -1))])
        
        sound = pygame.sndarray.make_sound(pygame.array.array('h', arr))
        sound.set_volume(volume)
        return sound
    except:
        return None

def play_background_music():
    """Play background music"""
    return create_sound(440, 0.5, 0.1)  # A4 note, soft volume

def play_eat_sound():
    """Play sound when eating food"""
    return create_sound(880, 0.2, 0.5)  # A5 note, louder for eating

def play_game_over_sound():
    """Play sound when game over"""
    return create_sound(220, 0.5, 0.4)  # A3 note, lower pitch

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
        # Play eat sound
        eat_sound = play_eat_sound()
        if eat_sound:
            eat_sound.play()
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
    st.session_state.game_speed = DIFFICULTY_LEVELS[st.session_state.difficulty]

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
col1, col2 = st.columns(2)
with col1:
    if st.button("🎵 播放背景音乐"):
        music = play_background_music()
        if music:
            music.play(-1)  # Loop indefinitely

with col2:
    if st.button("🔇 停止音乐"):
        try:
            pygame.mixer.stop()
        except:
            pass

# Game state management
if st.session_state.game_state == 'menu':
    st.markdown("### 欢迎来到贪吃蛇游戏！")
    st.markdown("使用键盘方向键或WASD键控制蛇的移动，吃到红色食物可以得分！")
    
    # Difficulty selection
    st.markdown("#### 🎯 选择难度")
    difficulty = st.selectbox("难度等级:", list(DIFFICULTY_LEVELS.keys()), 
                             index=list(DIFFICULTY_LEVELS.keys()).index(st.session_state.difficulty))
    st.session_state.difficulty = difficulty
    st.session_state.game_speed = DIFFICULTY_LEVELS[difficulty]
    
    # Show difficulty info
    if difficulty == '简单':
        st.info("🐌 简单模式：速度较慢，适合新手")
    elif difficulty == '中等':
        st.info("🚀 中等模式：标准速度，平衡体验")
    else:
        st.info("⚡ 困难模式：速度很快，挑战极限")
    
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
    - 🎮 **控制**: 使用键盘方向键(↑↓←→)或WASD键控制蛇的移动
    - 🍎 **食物**: 红色圆点，每吃一个得10分
    - ⚠️ **注意**: 不要撞墙或撞到自己
    - 🏆 **排行榜**: 查看历史最高分
    - 🎵 **音效**: 背景音乐和吃豆子音效
    - 🎯 **难度**: 简单、中等、困难三个等级
    """)
    
    st.markdown("### 控制说明")
    st.markdown("""
    - **方向键**: ↑(上) ↓(下) ←(左) →(右)
    - **WASD键**: W(上) S(下) A(左) D(右)
    - **空格键**: 暂停/继续游戏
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
    st.markdown("### 🎮 游戏控制")
    st.markdown("**键盘控制**: 方向键(↑↓←→) 或 WASD键 | **空格键**: 暂停")
    
    # Keyboard controls using st.text_input for key detection
    key_input = st.text_input("按键盘方向键或WASD键控制:", key="keyboard_input", placeholder="点击这里然后按键盘...")
    
    # Handle keyboard input
    if key_input:
        key = key_input.lower()
        if key in ['w', 'up'] and st.session_state.direction != (0, 1):
            st.session_state.direction = (0, -1)
        elif key in ['s', 'down'] and st.session_state.direction != (0, -1):
            st.session_state.direction = (0, 1)
        elif key in ['a', 'left'] and st.session_state.direction != (1, 0):
            st.session_state.direction = (-1, 0)
        elif key in ['d', 'right'] and st.session_state.direction != (-1, 0):
            st.session_state.direction = (1, 0)
        elif key == ' ':
            st.session_state.game_state = 'paused'
            st.rerun()
    
    # Button controls as backup
    st.markdown("**或使用按钮控制:**")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        if st.button("⬆️", key="up"):
            if st.session_state.direction != (0, 1):
                st.session_state.direction = (0, -1)
    
    with col2:
        if st.button("⬅️", key="left"):
            if st.session_state.direction != (1, 0):
                st.session_state.direction = (-1, 0)
    
    with col3:
        if st.button("⏸️", key="pause"):
            st.session_state.game_state = 'paused'
            st.rerun()
    
    with col4:
        if st.button("➡️", key="right"):
            if st.session_state.direction != (-1, 0):
                st.session_state.direction = (1, 0)
    
    with col5:
        if st.button("⬇️", key="down"):
            if st.session_state.direction != (0, -1):
                st.session_state.direction = (0, 1)
    
    # Score and difficulty display
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f'<div class="score-display">得分: {st.session_state.score}</div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="score-display">难度: {st.session_state.difficulty}</div>', unsafe_allow_html=True)
    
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
            # Play game over sound
            game_over_sound = play_game_over_sound()
            if game_over_sound:
                game_over_sound.play()
            st.rerun()
        else:
            time.sleep(st.session_state.game_speed)
            st.rerun()

elif st.session_state.game_state == 'paused':
    st.markdown("### ⏸️ 游戏暂停")
    st.markdown(f"当前得分: {st.session_state.score}")
    st.markdown(f"当前难度: {st.session_state.difficulty}")
    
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
    st.markdown(f"游戏难度: {st.session_state.difficulty}")
    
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
