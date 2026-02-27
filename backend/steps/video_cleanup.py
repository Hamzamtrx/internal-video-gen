"""Post-processing to clean up AI-generated video artifacts."""

import cv2
import numpy as np
from pathlib import Path


def get_face_box(frame, face_cascade):
    """Detect face and return bounding box."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.1, 4, minSize=(100, 100))
    if len(faces) > 0:
        # Return largest face
        areas = [w * h for (x, y, w, h) in faces]
        idx = np.argmax(areas)
        return faces[idx]
    return None


def normalize_frame_to_reference(frame, ref_face, current_face, target_size):
    """Scale and position frame so face matches reference."""
    if current_face is None or ref_face is None:
        return frame

    rx, ry, rw, rh = ref_face
    cx, cy, cw, ch = current_face

    h, w = frame.shape[:2]
    target_w, target_h = target_size

    # Calculate scale to match face size
    scale = rw / cw if cw > 0 else 1.0

    # Limit scale correction to reasonable range
    scale = np.clip(scale, 0.85, 1.15)

    if abs(scale - 1.0) > 0.01:
        # Scale frame
        new_w = int(w * scale)
        new_h = int(h * scale)
        scaled = cv2.resize(frame, (new_w, new_h))

        # Crop/pad to original size, keeping face centered
        face_center_x = int(cx * scale + cw * scale / 2)
        face_center_y = int(cy * scale + ch * scale / 2)

        # Where should face center be (same as reference)
        target_face_cx = rx + rw // 2
        target_face_cy = ry + rh // 2

        # Calculate offset
        offset_x = face_center_x - target_face_cx
        offset_y = face_center_y - target_face_cy

        # Crop region
        x1 = max(0, offset_x)
        y1 = max(0, offset_y)
        x2 = min(new_w, offset_x + target_w)
        y2 = min(new_h, offset_y + target_h)

        # Create output frame
        result = np.zeros((target_h, target_w, 3), dtype=np.uint8)

        # Calculate where to place the crop in the result
        dst_x1 = max(0, -offset_x)
        dst_y1 = max(0, -offset_y)
        dst_x2 = dst_x1 + (x2 - x1)
        dst_y2 = dst_y1 + (y2 - y1)

        if x2 > x1 and y2 > y1:
            result[dst_y1:dst_y2, dst_x1:dst_x2] = scaled[y1:y2, x1:x2]

        return result

    return frame


def stabilize_with_face_tracking(input_path: Path, output_path: Path) -> Path:
    """
    Stabilize video using face detection to maintain consistent framing.
    Keeps face at same size and position throughout.
    """
    # Load face detector
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    cap = cv2.VideoCapture(str(input_path))

    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

    # Find reference face from first few frames
    ref_face = None
    frames_to_check = []

    for _ in range(30):  # Check first 30 frames
        ret, frame = cap.read()
        if not ret:
            break
        frames_to_check.append(frame)
        face = get_face_box(frame, face_cascade)
        if face is not None:
            if ref_face is None:
                ref_face = face
            else:
                # Average with existing to get stable reference
                ref_face = tuple((np.array(ref_face) + np.array(face)) // 2)

    # Reset video
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    if ref_face is None:
        print("Warning: No face detected, skipping face-based stabilization")
        cap.release()
        out.release()
        # Just copy the file
        import shutil
        shutil.copy(input_path, output_path)
        return output_path

    print(f"Reference face: {ref_face}")

    # Process all frames
    frame_count = 0
    last_good_face = ref_face

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        face = get_face_box(frame, face_cascade)

        if face is not None:
            last_good_face = face
            # Normalize frame to match reference face size/position
            frame = normalize_frame_to_reference(frame, ref_face, face, (width, height))
        else:
            # Use last known face position
            frame = normalize_frame_to_reference(frame, ref_face, last_good_face, (width, height))

        out.write(frame)
        frame_count += 1

    print(f"Processed {frame_count} frames")

    cap.release()
    out.release()

    return output_path


def remove_glitch_frames(input_path: Path, output_path: Path, threshold: float = 40.0) -> Path:
    """
    Detect and replace glitchy frames (sudden large changes).
    Replaces bad frames with interpolation from neighbors.
    """
    cap = cv2.VideoCapture(str(input_path))

    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # Read all frames first to detect glitches
    frames = []
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(frame)
    cap.release()

    if len(frames) < 3:
        return input_path

    # Detect glitch frames
    glitch_indices = []
    for i in range(1, len(frames) - 1):
        prev_diff = np.mean(np.abs(frames[i].astype(float) - frames[i-1].astype(float)))
        next_diff = np.mean(np.abs(frames[i].astype(float) - frames[i+1].astype(float)))

        # If this frame is very different from both neighbors, it's likely a glitch
        if prev_diff > threshold and next_diff > threshold:
            glitch_indices.append(i)

    print(f"Found {len(glitch_indices)} potential glitch frames")

    # Replace glitch frames with blend of neighbors
    for idx in glitch_indices:
        if idx > 0 and idx < len(frames) - 1:
            frames[idx] = ((frames[idx-1].astype(float) + frames[idx+1].astype(float)) / 2).astype(np.uint8)

    # Write output
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

    for frame in frames:
        out.write(frame)

    out.release()

    return output_path


def aggressive_crop_stabilize(input_path: Path, output_path: Path, crop_percent: float = 0.1) -> Path:
    """
    Aggressively crop video to remove edge artifacts and zoom variations.
    Crops 10% from each edge and scales back up.
    """
    cap = cv2.VideoCapture(str(input_path))

    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # Calculate crop region
    crop_x = int(width * crop_percent)
    crop_y = int(height * crop_percent)
    crop_w = width - 2 * crop_x
    crop_h = height - 2 * crop_y

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Crop center
        cropped = frame[crop_y:crop_y+crop_h, crop_x:crop_x+crop_w]

        # Scale back to original size
        scaled = cv2.resize(cropped, (width, height), interpolation=cv2.INTER_LANCZOS4)

        out.write(scaled)

    cap.release()
    out.release()

    return output_path


def cleanup_video(input_path: Path, output_path: Path = None) -> Path:
    """
    Full cleanup pipeline:
    1. Face-based stabilization (consistent face size/position)
    2. Remove glitch frames
    3. Re-add original audio
    """
    from moviepy import VideoFileClip

    input_path = Path(input_path)

    if output_path is None:
        output_path = input_path.parent / f"{input_path.stem}_cleaned.mp4"
    else:
        output_path = Path(output_path)

    # Temp files
    temp_face_stab = input_path.parent / f"{input_path.stem}_temp_face.mp4"
    temp_deglitch = input_path.parent / f"{input_path.stem}_temp_deglitch.mp4"

    print(f"Step 1: Face-based stabilization (removing zoom/scale changes)...")
    stabilize_with_face_tracking(input_path, temp_face_stab)

    print(f"Step 2: Removing glitch frames...")
    remove_glitch_frames(temp_face_stab, temp_deglitch, threshold=35.0)

    print(f"Step 3: Re-adding audio...")
    original = VideoFileClip(str(input_path))
    cleaned_video = VideoFileClip(str(temp_deglitch))

    if original.audio is not None:
        final = cleaned_video.with_audio(original.audio)
    else:
        final = cleaned_video

    final.write_videofile(str(output_path), codec="libx264", audio_codec="aac", fps=30)

    original.close()
    cleaned_video.close()
    final.close()

    # Cleanup temp
    for temp in [temp_face_stab, temp_deglitch]:
        if temp.exists():
            temp.unlink()

    print(f"Cleanup complete: {output_path}")
    return output_path


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        input_file = Path(sys.argv[1])
        cleanup_video(input_file)
