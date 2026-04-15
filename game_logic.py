notes = []
score = 0

def update_notes(hands, height, current_time, slow_effect=0):
    global score
    result = None
    miss_count = 0
    score_deductions = 0
    bomb_hit = False

    for note in notes[:]:
        # Toc do roi phu thuoc slow_effect
        speed = 2 if slow_effect > 0 else 5
        if "speed" in note:
            speed = note["speed"]
        note["y"] += speed

        for (hx, hy) in hands:
            if abs(hx - note["x"]) < 50 and abs(hy - note["y"]) < 50:
                
                if note["type"] == "bomb":
                    # An vao bom - game over
                    score -= 50
                    bomb_hit = True
                    result = "bomb"
                    notes.remove(note)
                    break
                    
                elif note["type"] == "slow":
                    # Bat slow time - lam cham cac hat khac
                    slow_effect = 180  # 3 giay (60 fps)
                    score += 5
                    result = "slow"
                    
                    # Lam cham tat ca cac hat hien tai
                    for other_note in notes:
                        other_note["speed"] = 2
                    
                    notes.remove(note)
                    break
                    
                elif note["type"] == "shield":
                    # Bat shield - bao ve 1 lan miss
                    score += 5
                    result = "shield"
                    notes.remove(note)
                    break
                    
                else:  # normal note
                    # Bat duoc not nhac - luon la perfect hoac good
                    if abs(hy - note["y"]) < 25:
                        score += 10
                        result = "perfect"
                    else:
                        score += 5
                        result = "good"

                    notes.remove(note)
                    break

        if note["y"] > height:
            if note["type"] == "normal":
                # Mat not nhac binh thuong - tru diem
                score -= 5
                miss_count += 1
                score_deductions += 1
                result = "miss"
            notes.remove(note)

    return result, miss_count, score_deductions, bomb_hit