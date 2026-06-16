import tkinter as tk
from tkinter import messagebox, filedialog
import threading
import cv2
import numpy as np
from moviepy import VideoFileClip
from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip
import os

selected_video_path = ""

# --- Η ΛΟΓΙΚΗ ΤΟΥ AI (ΚΙΝΗΣΗ + ΕΝΤΑΣΗ ΕΚΦΩΝΗΤΗ) ---
def analyze_and_cut(video_path, clip_duration, status_label, progress_label):
    status_label.config(text="🔊 Απομονώνεται ο ήχος του αγώνα...")
    cut_timestamps = []
    
    try:
        clip = VideoFileClip(video_path)
        fps = clip.fps
        
        # --- ΑΦΤΙ AI: Ανάλυση Ήχου για Φωνές/Ένταση ---
        if clip.audio is not None:
            status_label.config(text="🎙️ Το AI ακούει τον εκφωνητή για έντονες στιγμές...")
            audio_fps = 10 
            audio_frames = clip.audio.to_soundarray(fps=audio_fps)
            volume_envelope = np.sqrt(np.mean(np.square(audio_frames), axis=1))
            
            audio_threshold = np.max(volume_envelope) * 0.75
            
            for i, vol in enumerate(volume_envelope):
                if vol > audio_threshold:
                    timestamp = i / audio_fps
                    cut_timestamps.append(timestamp)
        else:
            print("ℹ️ Το βίντεο δεν έχει ήχο. Θα συνεχίσουμε μόνο με την εικόνα.")
            
    except Exception as e:
        messagebox.showerror("Σφάλμα", f"Πρόβλημα στην ανάλυση ήχου: {e}")
        return

    # --- ΜΑΤΙ AI: Ανάλυση Κίνησης Κάμερας ---
    status_label.config(text="👁️ Το AI αναλύει την κίνηση της μπάλας/κάμερας...")
    prev_gray = None
    camera_direction = 0
    frame_count = 0

    for frame in clip.iter_frames(fps=fps, dtype='uint8'):
        frame_count += 1
        current_time = frame_count / fps
        
        if frame_count % 100 == 0:
            progress_label.config(text=f"Επεξεργασία εικόνας: λεπτό {current_time/60:.2f}")
        
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)

        if prev_gray is not None:
            flow = cv2.calcOpticalFlowFarneback(prev_gray, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            avg_move_x = np.mean(flow[..., 0])

            if avg_move_x > 2.2 and camera_direction <= 0:
                cut_timestamps.append(current_time)
                camera_direction = 1
            elif avg_move_x < -2.2 and camera_direction >= 0:
                cut_timestamps.append(current_time)
                camera_direction = -1

        prev_gray = gray

    clip.close()
    
    cleaned_cuts = []
    for t in sorted(cut_timestamps):
        if not cleaned_cuts or t - cleaned_cuts[-1] > 5:
            cleaned_cuts.append(t)
            
    if not cleaned_cuts:
        status_label.config(text="ℹ️ Δεν βρέθηκαν έντονες φάσεις.")
        progress_label.config(text="")
        return

    # --- ΨΑΛΙΔΙ: Κόψιμο ---
    status_label.config(text=f"🎬 Κόψιμο {len(cleaned_cuts)} έξυπνων κλιπ...")
    desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
    output_folder = os.path.join(desktop_path, "AI_Highlights")
    
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    for idx, timestamp in enumerate(cleaned_cuts):
        start_time = max(0, timestamp - (clip_duration / 2))
        end_time = timestamp + (clip_duration / 2)
        output_name = os.path.join(output_folder, f"highlight_{idx+1}_time_{int(timestamp)}s.mp4")
        try:
            ffmpeg_extract_subclip(video_path, start_time, end_time, targetname=output_name)
        except:
            pass

    status_label.config(text="🎉 Ολοκληρώθηκε!")
    progress_label.config(text="")
    messagebox.showinfo("Επιτυχία", f"Το AI εντόπισε {len(cleaned_cuts)} έντονες φάσεις! Τα κλιπ αποθηκεύτηκαν στο φάκελο 'AI_Highlights' στο Desktop σου!")

# --- ΓΡΑΦΙΚΟ ΠΕΡΙΒΑΛΛΟΝ (GUI) ---
def select_file():
    global selected_video_path
    file_path = filedialog.askopenfilename(title="Επιλέξτε βίντεο αγώνα", filetypes=[("Video Files", "*.mp4 *.avi *.mkv *.mov")])
    if file_path:
        selected_video_path = file_path
        file_label.config(text=f"📂 Επιλέχθηκε: {os.path.basename(file_path)}", fg="green")
        start_button.config(state=tk.NORMAL)

def start_process_thread():
    threading.Thread(target=lambda: analyze_and_cut(selected_video_path, 12, status_label, progress_label), daemon=True).start()

root = tk.Tk()
root.title("Smart AI Sports Cutter")
root.geometry("500x320")
root.resizable(False, False)

tk.Label(root, text="AI Video Cutter (Vision & Audio Mode)", font=("Arial", 14, "bold")).pack(pady=15)
select_button = tk.Button(root, text="📁 Επιλέξτε Βίντεο Αγώνα", font=("Arial", 10), command=select_file)
select_button.pack(pady=10)

file_label = tk.Label(root, text="Δεν έχει επιλεγεί αρχείο", font=("Arial", 9, "italic"), fg="red")
file_label.pack(pady=5)

start_button = tk.Button(root, text="ΕΝΑΡΞΗ ΕΞΥΠΝΟΥ ΚΟΨΙΜΑΤΟΣ", bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), state=tk.DISABLED, command=start_process_thread)
start_button.pack(pady=15)

status_label = tk.Label(root, text="Κατάσταση: Περιμένει αρχείο...", font=("Arial", 10, "italic"), fg="blue")
status_label.pack(pady=5)

progress_label = tk.Label(root, text="", font=("Arial", 9))
progress_label.pack()

root.mainloop()