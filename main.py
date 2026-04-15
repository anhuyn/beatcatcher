import cv2
import numpy as np
import pygame
import time
import os

from hand_tracking import get_hands
import game_logic as game

# ===== INIT =====
cap = cv2.VideoCapture(0)
pygame.mixer.init()
pygame.mixer.music.load("assets/bgm.mp3")

# Load sound effects
hit_sound = pygame.mixer.Sound("assets/hit.wav")

# Game variables
difficulty = 1  # 1: Easy, 2: Medium, 3: Hard
particles = []  # Particle effects
last_spawn_time = 0  # Thời gian spawn lần cuối
game_time = 60  # 1 phút chơi
slow_effect = 0  # Hiệu ứng slow time
miss_count = 0  # Số lần miss
score_deductions = 0  # Số lần trừ 5 điểm
game_over = False
game_won = False
level = 1

# ===== LOAD BEAT =====
with open("assets/beat_times.txt") as f:
    beat_times = [float(x.strip()) for x in f]

beat_index = 0
start_time = time.time()

# ===== LOAD IMAGE =====
def load_note_img():
    # Kiem tra file ton tai
    file_path = "assets/note.png"
    print(f"=== LOADING NOTE IMAGE ===")
    print(f"Current working directory: {os.getcwd()}")
    print(f"File exists: {os.path.exists(file_path)}")
    print(f"File absolute path: {os.path.abspath(file_path)}")
    
    # Load anh note.png that - thu voi OpenCV truoc
    note_img = cv2.imread(file_path, cv2.IMREAD_UNCHANGED)
    
    if note_img is None:
        print(f"OpenCV failed, trying PIL...")
        try:
            # Thu voi PIL neu OpenCV that bai
            from PIL import Image
            pil_img = Image.open(file_path)
            print(f"PIL loaded: {pil_img.size}, mode: {pil_img.mode}")
            
            # Chuyen sang numpy array
            note_img = np.array(pil_img)
            print(f"PIL to numpy shape: {note_img.shape}")
            
            # Neu la RGB, chuyen sang BGR
            if len(note_img.shape) == 3 and note_img.shape[2] == 3:
                note_img = cv2.cvtColor(note_img, cv2.COLOR_RGB2BGR)
                print("Converted RGB to BGR")
            
            # Neu khong co alpha, them alpha channel
            if len(note_img.shape) == 3 and note_img.shape[2] == 3:
                note_img = cv2.cvtColor(note_img, cv2.COLOR_BGR2BGRA)
                print("Added alpha channel")
                
        except Exception as e:
            print(f"PIL also failed: {e}")
            note_img = None
    
    if note_img is None:
        print(f"FAILED: Cannot load {file_path}, using fallback")
        # Fallback neu khong load duoc
        note_img = np.zeros((60,60,4), dtype='uint8')
        cv2.circle(note_img, (30,30), 25, (0,0,0,255), -1)
        cv2.circle(note_img, (30,30), 22, (255,255,0,255), -1)
        print("Created fallback note image")
    else:
        print(f"SUCCESS: Loaded {file_path} with shape: {note_img.shape}, dtype: {note_img.dtype}")
        # Resize neu can
        if note_img.shape[0] != 60 or note_img.shape[1] != 60:
            print(f"Resizing from {note_img.shape[:2]} to (60,60)")
            # Dung INTER_NEAREST de khong tao vien
            note_img = cv2.resize(note_img, (60, 60), interpolation=cv2.INTER_NEAREST)
            # Them alpha channel neu thieu
            if note_img.shape[2] == 3:
                print("Converting BGR to BGRA")
                note_img = cv2.cvtColor(note_img, cv2.COLOR_BGR2BGRA)
        else:
            print("Image size is already correct")
    return note_img

def load_bomb_img():
    # Load ảnh boml.png thật
    bomb_img = cv2.imread("assets/boml.png", cv2.IMREAD_UNCHANGED)
    
    if bomb_img is None:
        print(f"OpenCV failed, trying PIL...")
        try:
            # Thu voi PIL neu OpenCV that bai
            from PIL import Image
            pil_img = Image.open("assets/boml.png")
            print(f"PIL loaded: {pil_img.size}, mode: {pil_img.mode}")
            
            # Chuyen sang numpy array
            bomb_img = np.array(pil_img)
            print(f"PIL to numpy shape: {bomb_img.shape}")
            
            # Neu la RGB, chuyen sang BGR
            if len(bomb_img.shape) == 3 and bomb_img.shape[2] == 3:
                bomb_img = cv2.cvtColor(bomb_img, cv2.COLOR_RGB2BGR)
                print("Converted RGB to BGR")
            
            # Neu khong co alpha, them alpha channel
            if len(bomb_img.shape) == 3 and bomb_img.shape[2] == 3:
                bomb_img = cv2.cvtColor(bomb_img, cv2.COLOR_BGR2BGRA)
                print("Added alpha channel")
                
        except Exception as e:
            print(f"PIL also failed: {e}")
            bomb_img = None
    
    if bomb_img is None:
        print("Cannot load boml.png, using fallback")
        # Fallback nếu không load được
        bomb_img = np.zeros((60,60,4), dtype='uint8')
        cv2.circle(bomb_img, (30,30), 25, (0,0,0,255), -1)  # Viền đen
        cv2.circle(bomb_img, (30,30), 22, (255,0,0,255), -1)  # Đỏ
    else:
        print(f"Loaded boml.png with shape: {bomb_img.shape}")
        # Resize nếu cần
        if bomb_img.shape[0] != 60 or bomb_img.shape[1] != 60:
            bomb_img = cv2.resize(bomb_img, (60, 60), interpolation=cv2.INTER_NEAREST)
            # Thêm alpha channel nếu thiếu
            if bomb_img.shape[2] == 3:
                bomb_img = cv2.cvtColor(bomb_img, cv2.COLOR_BGR2BGRA)
    return bomb_img

def create_slow_img():
    img = np.zeros((60,60,4), dtype='uint8')
    # Vẽ slow màu xanh dương
    cv2.circle(img, (30,30), 25, (0,0,0,255), -1)  # Viền đen
    cv2.circle(img, (30,30), 22, (0,0,255,255), -1)  # Xanh dương
    return img

def load_shield_img():
    # Load anh shield.png that
    file_path = "assets/shield.png"
    print(f"=== LOADING SHIELD IMAGE ===")
    print(f"Shield file exists: {os.path.exists(file_path)}")
    print(f"Shield absolute path: {os.path.abspath(file_path)}")
    
    # Load anh shield.png that - thu voi OpenCV truoc
    shield_img = cv2.imread(file_path, cv2.IMREAD_UNCHANGED)
    
    if shield_img is None:
        print(f"OpenCV failed, trying PIL...")
        try:
            # Thu voi PIL neu OpenCV that bai
            from PIL import Image
            pil_img = Image.open(file_path)
            print(f"PIL loaded: {pil_img.size}, mode: {pil_img.mode}")
            
            # Chuyen sang numpy array
            shield_img = np.array(pil_img)
            print(f"PIL to numpy shape: {shield_img.shape}")
            
            # Neu la RGB, chuyen sang BGR
            if len(shield_img.shape) == 3 and shield_img.shape[2] == 3:
                shield_img = cv2.cvtColor(shield_img, cv2.COLOR_RGB2BGR)
                print("Converted RGB to BGR")
            
            # Neu khong co alpha, them alpha channel
            if len(shield_img.shape) == 3 and shield_img.shape[2] == 3:
                shield_img = cv2.cvtColor(shield_img, cv2.COLOR_BGR2BGRA)
                print("Added alpha channel")
                
        except Exception as e:
            print(f"PIL also failed: {e}")
            shield_img = None
    
    if shield_img is None:
        print(f"FAILED: Cannot load {file_path}, using fallback")
        # Fallback neu khong load duoc
        shield_img = np.zeros((60,60,4), dtype='uint8')
        cv2.circle(shield_img, (30,30), 25, (0,0,0,255), -1)  # Viên den
        cv2.circle(shield_img, (30,30), 22, (0,255,0,255), -1)  # Xanh la
        print("Created fallback shield image")
    else:
        print(f"SUCCESS: Loaded {file_path} with shape: {shield_img.shape}, dtype: {shield_img.dtype}")
        # Resize neu can
        if shield_img.shape[0] != 60 or shield_img.shape[1] != 60:
            print(f"Resizing from {shield_img.shape[:2]} to (60,60)")
            shield_img = cv2.resize(shield_img, (60, 60), interpolation=cv2.INTER_NEAREST)
            # Them alpha channel neu thieu
            if shield_img.shape[2] == 3:
                print("Converting BGR to BGRA")
                shield_img = cv2.cvtColor(shield_img, cv2.COLOR_BGR2BGRA)
        else:
            print("Image size is already correct")
    return shield_img

note_img = load_note_img()
bomb_img = load_bomb_img()
slow_img = create_slow_img()
shield_img = load_shield_img()

# ===== DRAW PNG =====
def draw_png(bg, img, x, y):
    h, w = img.shape[:2]
    if y+h > bg.shape[0] or x+w > bg.shape[1]:
        return

    if img.shape[2] == 4:
        # Co alpha channel - xu ly tot hon
        alpha = img[:,:,3] / 255.0
        
        # Tang threshold de loai bo nhung pixel gan trong suot
        mask = alpha > 0.2
        
        # Tao anti-aliasing mask cho vien
        alpha_smooth = alpha.copy()
        alpha_smooth[alpha <= 0.2] = 0
        alpha_smooth[alpha >= 0.8] = 1
        
        for c in range(3):
            # Dung alpha smooth cho blending tot hon
            # Chi su dung mask 2D de broadcast dung voi bg slice
            bg[y:y+h, x:x+w, c] = np.where(mask,
                (1-alpha_smooth)*bg[y:y+h, x:x+w, c] + alpha_smooth*img[:,:,c], 
                bg[y:y+h, x:x+w, c])
    else:
        # Khong co alpha channel - loai bo nen den tot hon
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Tang threshold de loai bo nhung pixel gan den
        mask = gray > 50
        
        # Ap Gaussian blur de lam mem vien
        mask_smooth = cv2.GaussianBlur(mask.astype(np.float32), (5,5), 0)
        mask_smooth = mask_smooth > 0.7
        
        # Tao anti-aliasing mask cho vien
        alpha_mask = mask_smooth.copy()
        alpha_mask[alpha_mask <= 0.3] = 0
        alpha_mask[alpha_mask >= 0.8] = 1
        
        for c in range(3):
            # Dung alpha mask de blending tot hon
            bg[y:y+h, x:x+w, c] = np.where(mask_smooth,
                img[:,:,c], bg[y:y+h, x:x+w, c])

# ===== CHARACTER SELECTION =====
def show_character_selection():
    selection_bg = np.zeros((480, 640, 3), dtype='uint8')
    
    # Load character images with alpha channel
    female_img_orig = cv2.imread("assets/female.png", cv2.IMREAD_UNCHANGED)
    male_img_orig = cv2.imread("assets/male.png", cv2.IMREAD_UNCHANGED)
    
    # Create transparent background for character display
    female_img = np.zeros((200, 150, 4), dtype='uint8')
    male_img = np.zeros((200, 150, 4), dtype='uint8')
    
    if female_img_orig is not None:
        female_img_resized = cv2.resize(female_img_orig, (150, 200), interpolation=cv2.INTER_AREA)
        # Center the resized image in the display area
        y_offset = (200 - female_img_resized.shape[0]) // 2
        x_offset = (150 - female_img_resized.shape[1]) // 2
        female_img[y_offset:y_offset+female_img_resized.shape[0], 
                   x_offset:x_offset+female_img_resized.shape[1]] = female_img_resized
    else:
        cv2.putText(female_img[:,:,:3], "FEMALE", (30, 100), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    if male_img_orig is not None:
        male_img_resized = cv2.resize(male_img_orig, (150, 200), interpolation=cv2.INTER_AREA)
        # Center the resized image in the display area
        y_offset = (200 - male_img_resized.shape[0]) // 2
        x_offset = (150 - male_img_resized.shape[1]) // 2
        male_img[y_offset:y_offset+male_img_resized.shape[0], 
                 x_offset:x_offset+male_img_resized.shape[1]] = male_img_resized
    else:
        cv2.putText(male_img[:,:,:3], "MALE", (40, 100), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    selected_character = None
    
    while selected_character is None:
        # Draw background
        selection_bg[:] = (50, 50, 100)
        
        # Title
        cv2.putText(selection_bg, "CHOOSE YOUR CHARACTER", (120, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
        
        # Draw character images with alpha blending
        draw_png(selection_bg, female_img, 100, 100)
        draw_png(selection_bg, male_img, 390, 100)
        
        # Labels
        cv2.putText(selection_bg, "FEMALE (Press F)", (120, 330), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        cv2.putText(selection_bg, "MALE (Press M)", (420, 330), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        
        # Instructions
        cv2.putText(selection_bg, "Press F for Female or M for Male", (140, 420), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
        
        cv2.imshow("Beat Catcher - Character Selection", selection_bg)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('f') or key == ord('F'):
            selected_character = "female"
        elif key == ord('m') or key == ord('M'):
            selected_character = "male"
        elif key == 27:  # ESC
            return None
    
    cv2.destroyAllWindows()
    return selected_character

# ===== INTRO SCREEN =====
def show_intro():
    # Load intro video
    cap_intro = cv2.VideoCapture("assets/intro.mp4")
    
    if not cap_intro.isOpened():
        print("Cannot open intro video, using text intro instead")
        cap_intro.release()
        # Fallback to text intro
        intro_bg = np.zeros((480, 640, 3), dtype='uint8')
        pygame.mixer.music.load("assets/intro.mp3")
        pygame.mixer.music.play(1)
        
        start_time = time.time()
        while time.time() - start_time < 3:
            intro_bg[:] = (20, 20, 50)
            cv2.putText(intro_bg, "CHAO MUNG BAN DEN VOI", (80, 200), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
            cv2.putText(intro_bg, "THE GIOI AM THANH", (120, 250), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
            cv2.imshow("Beat Catcher - Intro", intro_bg)
            if cv2.waitKey(1) & 0xFF != 255:
                break
        pygame.mixer.music.stop()
        return
    
    # Play intro video with sound
    pygame.mixer.music.load("assets/intro.mp3")
    pygame.mixer.music.play(1)
    
    while True:
        ret, frame = cap_intro.read()
        if not ret:
            break
            
        # Resize frame to fit window
        frame = cv2.resize(frame, (640, 480))
        
        cv2.imshow("Beat Catcher - Intro", frame)
        
        key = cv2.waitKey(30) & 0xFF  # ~30fps
        if key != 255:  # Any key pressed
            break

# ===== GAME OVER SCREEN =====
def show_game_over():
    global level
    game_over_bg = np.zeros((480, 640, 3), dtype='uint8')
    
    while True:
        game_over_bg[:] = (20, 20, 50)
        
        if game_won:
            cv2.putText(game_over_bg, "CONGRATULATIONS!", (120, 150), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 3)
            cv2.putText(game_over_bg, f"Level {level} Complete!", (180, 200), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 0), 2)
            cv2.putText(game_over_bg, f"Final Score: {game.score}", (180, 250), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
            cv2.putText(game_over_bg, "Press SPACE for Level 2", (150, 320), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2)
        else:
            cv2.putText(game_over_bg, "GAME OVER", (200, 150), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
            cv2.putText(game_over_bg, f"Final Score: {game.score}", (180, 200), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
            cv2.putText(game_over_bg, "Press SPACE to Retry", (170, 250), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2)
            cv2.putText(game_over_bg, "Press ESC to Exit", (180, 300), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2)
        
        cv2.imshow("Beat Catcher - Game Over", game_over_bg)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord(' '):  # SPACE
            if game_won:
                # Reset cho màn 2
                reset_game()
                level = 2
                return True
            else:
                # Reset và chơi lại
                reset_game()
                return True
        elif key == 27:  # ESC
            return False

def reset_game():
    global game_over, game_won, miss_count, score_deductions, slow_effect
    global start_time, last_spawn_time, game_time
    
    game.notes.clear()
    game.score = 0
    game_over = False
    game_won = False
    miss_count = 0
    score_deductions = 0
    slow_effect = 0
    start_time = time.time()
    last_spawn_time = 0
    game_time = 60

# ===== START =====
show_intro()

character = show_character_selection()
if character is None:
    exit()

pygame.mixer.music.load("assets/bgm.mp3")  # Load game music
pygame.mixer.music.play(-1)

while True:
    ret, frame = cap.read()
    frame = cv2.flip(frame,1)
    h,w,_ = frame.shape

    game_bg = np.zeros((h,w,3),dtype='uint8')

    # ===== TIME =====
    current_time = time.time() - start_time
    
    # Kiểm tra game over
    if current_time >= game_time:
        game_over = True
        game_won = True  # Hoàn thành 1 phút
    
    # Kiểm tra thua game
    if score_deductions >= 5 or game_over and not game_won:
        game_over = True
        game_won = False
    
    # Hiệu ứng slow time
    if slow_effect > 0:
        slow_effect -= 1
        if slow_effect == 0:
            # Reset tốc độ rơi về bình thường
            for note in game.notes:
                note["speed"] = 5
    
    # Nếu game over, hiển thị màn hình kết thúc
    if game_over:
        show_game_over()
        break

    # ===== SPAWN ITEMS THEO BEAT =====
    # Spawn ngẫu nhiên: normal, bom, slow, shield
    if current_time - last_spawn_time >= 1.0:  # Mỗi 1 giây
        # Random item type
        item_type = np.random.choice(["normal", "bomb", "slow", "shield"], p=[0.6, 0.2, 0.1, 0.1])
        
        # Debug spawn info
        print(f"Spawning {item_type} at time {current_time}")
        
        game.notes.append({
            "x": np.random.randint(100, w-100),
            "y": 0,
            "type": item_type,
            "time": current_time
        })
        last_spawn_time = current_time

    # ===== HAND =====
    hands = get_hands(frame)
    for i, (x,y) in enumerate(hands):
        # Tạo màu theo giới tính đã chọn
        if character == "female":
            palm_color = (255, 192, 203)  # Bàn tay nữ - màu hồng
            finger_color = (255, 182, 193)  # Ngón tay nữ - hồng nhạt
        else:
            palm_color = (0, 255, 255)  # Bàn tay nam - màu cyan/xanh dương sáng
            finger_color = (0, 200, 255)  # Ngón tay nam - xanh dương

        # Vẽ lòng bàn tay (hình oval)
        cv2.ellipse(game_bg, (x, y), (25, 20), 0, 0, 360, palm_color, -1)

        # Vẽ các ngón tay với độ dài khác nhau
        # Ngón cái
        cv2.ellipse(game_bg, (x-20, y-5), (8, 15), -30, 0, 360, finger_color, -1)
        cv2.line(game_bg, (x-15, y), (x-20, y-5), palm_color, 5)

        # Ngón trỏ (dài nhất)
        cv2.ellipse(game_bg, (x+15, y-20), (7, 20), 0, 0, 360, finger_color, -1)
        cv2.line(game_bg, (x+10, y-5), (x+15, y-20), palm_color, 5)

        # Ngón giữa
        cv2.ellipse(game_bg, (x, y-22), (7, 22), 0, 0, 360, finger_color, -1)
        cv2.line(game_bg, (x, y-5), (x, y-22), palm_color, 5)

        # Ngón áp út
        cv2.ellipse(game_bg, (x-12, y-18), (6, 18), 0, 0, 360, finger_color, -1)
        cv2.line(game_bg, (x-8, y-5), (x-12, y-18), palm_color, 5)

        # Ngón út (ngắn nhất)
        cv2.ellipse(game_bg, (x-20, y-15), (5, 15), 0, 0, 360, finger_color, -1)
        cv2.line(game_bg, (x-15, y-3), (x-20, y-15), palm_color, 5)

    # ===== UPDATE =====
    result, new_miss, new_deductions, bomb_hit = game.update_notes(hands,h,current_time,slow_effect)
    
    # Câp nhât global variables
    miss_count += new_miss
    score_deductions += new_deductions
    
    # Add particle effects and sound when catching items
    if result in ["perfect", "good", "slow"]:
        # Phát âm thanh hit
        hit_sound.play()
        
        for (x,y) in hands:
            for i in range(10):  # Create 10 particles
                particle = {
                    "x": x + np.random.randint(-30, 30),
                    "y": y + np.random.randint(-30, 30),
                    "vx": np.random.randint(-5, 5),
                    "vy": np.random.randint(-8, -2),
                    "life": 30,
                    "color": (255, 255, 0) if result == "perfect" else (0, 255, 0) if result == "good" else (100, 200, 255)
                }
                particles.append(particle)
    
    # Kiem tra bom hit
    if bomb_hit:
        game_over = True
        game_won = False
    
    # Kiem tra slow effect
    if result == "slow":
        slow_effect = 180  # 3 giây

    # ===== VẼ ITEMS =====
    for note in game.notes:
        if note["type"] == "normal":
            draw_png(game_bg, note_img, note["x"], note["y"])
        elif note["type"] == "bomb":
            draw_png(game_bg, bomb_img, note["x"], note["y"])
        elif note["type"] == "slow":
            draw_png(game_bg, slow_img, note["x"], note["y"])
        elif note["type"] == "shield":
            draw_png(game_bg, shield_img, note["x"], note["y"])

    # ===== UPDATE PARTICLES =====
    for particle in particles[:]:
        particle["x"] += particle["vx"]
        particle["y"] += particle["vy"]
        particle["vy"] += 0.5  # Gravity
        particle["life"] -= 1
        
        if particle["life"] > 0:
            cv2.circle(game_bg, (int(particle["x"]), int(particle["y"])), 3, particle["color"], -1)
        
    # Remove dead particles
    particles[:] = [p for p in particles if p["life"] > 0]
    
    # ===== UI =====
    cv2.putText(game_bg,f"Score: {game.score}",(20,50),
                cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
    cv2.putText(game_bg,f"Time: {int(game_time - current_time)}s",(20,80),
                cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,255,255),2)
    cv2.putText(game_bg,f"Miss: {miss_count}/5",(20,110),
                cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,100,100),2)
    
    if slow_effect > 0:
        cv2.putText(game_bg,f"SLOW: {slow_effect}",(20,140),
                    cv2.FONT_HERSHEY_SIMPLEX,0.6,(100,200,255),2)
    
    # Huong dan choi lai
    cv2.putText(game_bg,"Press R to Restart",(20,170),
                cv2.FONT_HERSHEY_SIMPLEX,0.5,(200,200,200),1)

    if result == "perfect":
        cv2.putText(game_bg,"PERFECT!",(300,200),
                    cv2.FONT_HERSHEY_SIMPLEX,1.5,(0,255,255),3)
    elif result == "good":
        cv2.putText(game_bg,"GOOD",(300,200),
                    cv2.FONT_HERSHEY_SIMPLEX,1.5,(0,255,0),3)
    elif result == "miss":
        cv2.putText(game_bg,"MISS",(300,200),
                    cv2.FONT_HERSHEY_SIMPLEX,1.5,(0,0,255),3)

    # ===== CAMERA NHỎ =====
    small = cv2.resize(frame,(200,150))
    game_bg[20:170,w-220:w-20]=small

    cv2.imshow("Beat Catcher PRO",game_bg)

    key = cv2.waitKey(1) & 0xFF
    if key == 27:
        break
    elif key == ord('r') or key == ord('R'):
        # Choi lai game
        reset_game()
        print("Game restarted!")
    elif key >= ord('1') and key <= ord('3'):
        difficulty = key - ord('0')  # Set difficulty 1-3

cap.release()
cv2.destroyAllWindows()