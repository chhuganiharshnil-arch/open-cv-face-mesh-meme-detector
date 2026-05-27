# MemeCV 🎭

**Your face. Your hands. Your memes.**

Welcome to **MemeCV**, an OpenCV and MediaPipe-powered real-time meme generator that watches your expressions and hand gestures to instantly summon the perfect meme! Why react with words when you can react with a real-time meme popup?

## 🛠 Setup Guide

Follow these steps to get your meme detector up and running:

1. **Clone the repository:**
   Ensure you have the project files locally. If you've just downloaded `MemeCV.zip`, unzip it!

2. **Install Dependencies:**
   Make sure you have Python installed (Python 3.7+ recommended). Install the required libraries using `pip`:
   ```bash
   pip install -r MemeCV/requirements.txt
   ```
   *(This will install `opencv-python` and `mediapipe`)*

3. **Add Your Meme Images:**
   Place your specific meme images in the `MemeCV/assets/new/` folder. The application expects the following exact filenames:
   - `109fb257daabe2f3db63bd7bc1944934.jpg` (Triggers on: Smile / Peace Sign)
   - `maxresdefault.jpg` (Triggers on: Thinking / Default)
   - `7dc6efbOfe7548ae00dd6143e739f630.jpg` (Triggers on: Thumbs Up)
   - `bc3d38ffc8a2e9a574bb54d3bffa5445.jpg` (Triggers on: Timeout)

   *Note: If the images are missing, the app will gracefully generate a placeholder text image.*

4. **Run the Detector:**
   Fire up the webcam and start meme-ing!
   ```bash
   python MemeCV/main.py
   ```
   *(Press **ESC** to exit the application)*

   *Windows Users:* Ensure you run this from Command Prompt or PowerShell, not WSL2, as WSL2 does not have native direct access to your USB webcam.

## 🧠 How the Magic Works (Mesh Points & Triggers)

MemeCV uses Google's **MediaPipe** to track your face and hand landmarks in 3D space. Here is how the raw mesh points are mathematically translated into meme triggers:

### 1. 😁 Big Smile (`GESTURE_SMILE`)
- **Landmarks Used:**
  - Mouth corners: `61` (left) & `291` (right)
  - Lips: `13` (top) & `14` (bottom)
  - Temples (for face width): `234` (left) & `454` (right)
- **Logic:** We calculate the width of the mouth (distance between corners) and the height of the mouth (distance between top and bottom lips). These are compared to the overall face width. If the mouth width ratio is > 35% and the height ratio is > 15%, you are officially grinning wide enough to trigger a smile meme!

### 2. 🤔 Thinking / Looking Up (`GESTURE_THINKING`)
- **Landmarks Used:**
  - Nose tip: `1`
  - Chin: `152`
  - Forehead: `10`
- **Logic:** We measure the distance from the nose tip to the chin, and from the nose tip to the forehead. When you tilt your head back to look up, the nose-to-chin distance becomes significantly larger than the nose-to-forehead distance. A ratio greater than `1.4` triggers the thinking meme!

### 3. ✌️ Peace Sign (`GESTURE_PEACE`)
- **Landmarks Used (Hands):**
  - Finger tips: `8` (index), `12` (middle), `16` (ring), `20` (pinky)
  - Finger PIP joints: `6`, `10`, `14`, `18`
- **Logic:** Hand gestures are analyzed by checking if a finger is "up" or "down" (if the y-coordinate of the tip is lower than the joint below it). The peace sign is detected when the **index** and **middle** fingers are UP, while the **ring** and **pinky** fingers are DOWN.

### 4. 👍 Thumbs Up (`GESTURE_THUMBS_UP`)
- **Landmarks Used (Hands):**
  - Thumb: tip `4`, base `2`, wrist `0`
  - Other fingers (to ensure they are closed)
- **Logic:** First, we make sure the thumb is extended (the distance from the tip to the wrist is > 1.2x the distance from the base to the wrist). Second, we check that all other fingers are curled DOWN. Finally, we ensure the thumb is pointing UP (the y-coordinate of the thumb tip is less than the wrist).

### 5. ⏸️ Timeout (`GESTURE_TIMEOUT`)
- **Landmarks Used (Multi-Hand):**
  - Index tip of one hand: `8`
  - Palm center of the other hand: `9`
- **Logic:** This requires both hands in the frame. The app calculates the normalized distance between the index fingertip of the "stem" hand and the palm center of the "bar" hand. If the distance falls below a `0.1` threshold (they are practically touching in a 'T' shape), you get a timeout meme!

---

**Get ready to turn your webcam feed into a live meme factory!**
