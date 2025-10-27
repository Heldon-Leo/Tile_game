import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import time, random, requests
from io import BytesIO

# ----------------- Board Configurations -----------------
ORDERED = [[1,2,3],[4,5,6],[7,8,0]]
REVERSE = [[8,7,6],[5,4,3],[2,1,0]]
SPIRAL = [[1,2,3],[8,0,4],[7,6,5]]

CELL = 120
GRID_PAD = 16
WIDTH = CELL*3+GRID_PAD*2
HEIGHT = CELL*3+GRID_PAD*2
ANIM_DELAY = 0.25
TILE_COLORS = ["#FFB3BA","#FFDFBA","#FFFFBA","#BAFFC9","#BAE1FF","#E6BAFF","#FFD6A5","#BDE0FE"]

# background image (optional)
bg_url = "https://images.unsplash.com/photo-1503264116251-35a269479413?auto=format&fit=crop&w=1500&q=80"
try:
    response = requests.get(bg_url, timeout=5)
    background = Image.open(BytesIO(response.content))
except Exception:
    background = Image.new("RGB", (WIDTH, HEIGHT), (240,240,240))

def draw_board(board):
    bg = background.resize((WIDTH, HEIGHT)).convert("RGBA")
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (255,255,255,210))
    img = Image.alpha_composite(bg, overlay)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 36)
    except Exception:
        font = ImageFont.load_default()
    for r in range(3):
        for c in range(3):
            v = board[r][c]
            x0 = GRID_PAD + c*CELL
            y0 = GRID_PAD + r*CELL
            if v != 0:
                draw.rectangle([x0+10, y0+10, x0+CELL-10, y0+CELL-10],
                               fill=TILE_COLORS[(v-1)%len(TILE_COLORS)], outline="#333", width=3)
                bbox = draw.textbbox((0,0), str(v), font=font)
                w, h = bbox[2]-bbox[0], bbox[3]-bbox[1]
                draw.text((x0+CELL/2-w/2, y0+CELL/2-h/2), str(v), fill="#222", font=font)
            else:
                draw.rectangle([x0+10, y0+10, x0+CELL-10, y0+CELL-10],
                               fill=(245,245,245), outline="#999", width=2)
    return img

def find_zero(b):
    for i in range(3):
        for j in range(3):
            if b[i][j] == 0:
                return (i,j)
    return None

def valid_moves(pos):
    i,j = pos
    moves = []
    if i>0: moves.append((-1,0))
    if i<2: moves.append((1,0))
    if j>0: moves.append((0,-1))
    if j<2: moves.append((0,1))
    return moves

def swap_copy(b, p1, p2):
    nb = [row[:] for row in b]
    i1,j1 = p1; i2,j2 = p2
    nb[i1][j1], nb[i2][j2] = nb[i2][j2], nb[i1][j1]
    return nb

def board_equal(a,b):
    return all(a[r][c]==b[r][c] for r in range(3) for c in range(3))

# ----------------- Streamlit App -----------------
st.set_page_config(page_title="8-Tile Puzzle (Moves & Timer)", layout="centered")
st.title("🧩 8-Tile Puzzle — Click to Slide (Moves & Timer)")

if "board" not in st.session_state:
    st.session_state.board = [row[:] for row in ORDERED]
if "goal" not in st.session_state:
    st.session_state.goal = [row[:] for row in ORDERED]
if "moves" not in st.session_state:
    st.session_state.moves = 0
if "start_time" not in st.session_state:
    st.session_state.start_time = None
if "running" not in st.session_state:
    st.session_state.running = False
if "animating" not in st.session_state:
    st.session_state.animating = False

left, right = st.columns([1,2])
with left:
    pattern = st.selectbox("Choose Goal Pattern", ["Ordered","Reverse","Spiral","Random","Custom"])
    difficulty = st.radio("Shuffle Strength", ["Easy","Medium","Hard"], index=1, horizontal=True)
    if pattern == "Ordered":
        goal_cfg = ORDERED
    elif pattern == "Reverse":
        goal_cfg = REVERSE
    elif pattern == "Spiral":
        goal_cfg = SPIRAL
    elif pattern == "Random":
        flat = list(range(9))
        random.shuffle(flat)
        goal_cfg = [flat[i*3:(i+1)*3] for i in range(3)]
    else:
        custom = st.text_input("Enter 9 numbers (0..8) separated by spaces", "1 2 3 4 5 6 7 8 0")
        try:
            nums = [int(x) for x in custom.strip().split()][:9]
            if len(nums)==9 and sorted(nums)==list(range(9)):
                goal_cfg = [nums[i*3:(i+1)*3] for i in range(3)]
            else:
                st.warning("Invalid custom input — using Ordered pattern.")
                goal_cfg = ORDERED
        except:
            st.warning("Invalid custom input — using Ordered pattern.")
            goal_cfg = ORDERED

    st.session_state.goal = [row[:] for row in goal_cfg]

    if st.button("🔀 Shuffle"):
        b = [row[:] for row in st.session_state.goal]
        steps = {"Easy":10, "Medium":25, "Hard":50}[difficulty]
        for _ in range(steps):
            z = find_zero(b)
            mv = random.choice(valid_moves(z))
            nz = (z[0]+mv[0], z[1]+mv[1])
            b = swap_copy(b, z, nz)
        st.session_state.board = b
        st.session_state.moves = 0
        st.session_state.start_time = time.time()
        st.session_state.running = True

    if st.button("↩️ Reset"):
        st.session_state.board = [row[:] for row in st.session_state.goal]
        st.session_state.moves = 0
        st.session_state.start_time = None
        st.session_state.running = False

    solve_direct = st.button("🧠 Solve (animate to pattern)")

with right:
    board_placeholder = st.empty()
    info_placeholder = st.empty()

def render():
    board_placeholder.image(draw_board(st.session_state.board), use_container_width=True)
    elapsed = 0
    if st.session_state.start_time and st.session_state.running:
        elapsed = int(time.time() - st.session_state.start_time)
    info_placeholder.markdown(f"**Moves:** {st.session_state.moves} &nbsp;&nbsp;&nbsp; **Time:** {elapsed//60:02d}:{elapsed%60:02d}")

render()

cols = st.columns(3)
for r in range(3):
    for c in range(3):
        with cols[c]:
            val = st.session_state.board[r][c]
            key = f"tile_{r}_{c}"
            if val == 0:
                st.button(" ", key=key, disabled=True)
            else:
                if st.button(str(val), key=key):
                    z = find_zero(st.session_state.board)
                    if (abs(z[0]-r)+abs(z[1]-c)) == 1 and not st.session_state.get("animating", False):
                        st.session_state.board = swap_copy(st.session_state.board, (r,c), z)
                        st.session_state.moves += 1
                        if not st.session_state.start_time:
                            st.session_state.start_time = time.time()
                            st.session_state.running = True
                        render()  # update directly (no rerun)
                    else:
                        pass  # invalid move ignored

# Solve animation
if solve_direct and not st.session_state.get("animating", False):
    st.session_state.animating = True
    flat_curr = sum(st.session_state.board, [])
    flat_goal = sum(st.session_state.goal, [])
    for idx in range(9):
        if flat_curr[idx] != flat_goal[idx]:
            target_val = flat_goal[idx]
            cur_pos = flat_curr.index(target_val)
            flat_curr[idx], flat_curr[cur_pos] = flat_curr[cur_pos], flat_curr[idx]
            st.session_state.board = [flat_curr[i*3:(i+1)*3] for i in range(3)]
            st.session_state.moves += 1
            if not st.session_state.start_time:
                st.session_state.start_time = time.time()
                st.session_state.running = True
            render()
            time.sleep(ANIM_DELAY)
    st.session_state.animating = False
    render()
    if board_equal(st.session_state.board, st.session_state.goal):
        st.success(f"🎉 Puzzle arranged to pattern in {st.session_state.moves} moves!")
    else:
        st.warning("⚠ Could not fully arrange puzzle.")

if board_equal(st.session_state.board, st.session_state.goal) and st.session_state.running:
    render()
    st.success(f"🎉 You solved the puzzle in {st.session_state.moves} moves!")
    st.session_state.running = False
