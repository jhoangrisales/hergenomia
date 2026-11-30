# Remotion Avatar Ergonomics Video Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and render an animated ergonomics video in Remotion starring a 3D cartoon avatar, featuring kinetic motion graphics and an automated multi-agent parallel chunk-rendering pipeline with FFmpeg concatenation.

**Architecture:** 
A standalone React + Remotion project in `video/` with 4 modular scenes (`Scene1Hook`, `Scene2ErgonomicRules`, `Scene3AiVision`, `Scene4Outro`). Colombian Spanish neural voiceovers and kinetic captions are synchronized with spring-animated avatar poses. A parallel rendering runner (`scripts/render_parallel.py`) splits frame ranges across concurrent worker processes and losslessly concatenates them using FFmpeg.

**Tech Stack:** Remotion (React, TypeScript), Node.js, Python (edge-tts, multiprocessing), FFmpeg.

**Spec:** `C:\Users\mazoj\.gemini\antigravity\brain\4c4081b5-ad21-4fdf-ad0d-ac54722e9bd7\avatar_and_script_proposal.md`

## Global Constraints

- Resolution: 1920x1080 (1080p landscape) at 30 FPS.
- Total duration: 35 seconds (1050 frames).
- Avatar: 3D cartoon character based on approved Option B references.
- Audio: High-fidelity Latin/Colombian neural voiceover (`es-CO-SalomeNeural` or `es-CO-GonzaloNeural`).
- Parallel Rendering: Split rendering by frame ranges without re-encoding quality loss during final concat.

## Review Focus

- Node.js & FFmpeg availability: Winget must successfully provision both runtimes in PATH.
- Audio-Visual timing drift: Voiceover durations must match frame length in Remotion sequences.
- Chunk boundary seam artifacts: Parallel rendered chunks must use matching keyframe/GOP settings so FFmpeg concat produces seamless playback.
- Alpha transparency/keying: Avatar images must blend cleanly with background scenes.
- Windows file path compatibility: All scripts must support Windows backslash and drive paths.

---

### Task 1: Environment Provisioning & Remotion Project Scaffolding

**Files:**
- Create: `video/package.json`
- Create: `video/tsconfig.json`
- Create: `video/src/index.ts`
- Create: `video/src/Root.tsx`

**Interfaces:**
- Consumes: System shell / winget
- Produces: Working Remotion project with `@remotion/cli`, `remotion`, `react`, `react-dom`

- [ ] **Step 1: Check and install Node.js and FFmpeg via winget if missing**
- [ ] **Step 2: Verify `node -v`, `npm -v`, and `ffmpeg -version` return valid versions**
- [ ] **Step 3: Initialize `video/` directory and install Remotion dependencies**
- [ ] **Step 4: Create minimal `video/src/Root.tsx` and `video/src/index.ts`**
- [ ] **Step 5: Run `npx remotion compositions` to verify project builds**

---

### Task 2: Voiceover Audio Synthesis & Avatar Asset Preparation

**Files:**
- Create: `scripts/generate_video_audio.py`
- Create: `video/public/avatars/avatar_welcome.png`
- Create: `video/public/avatars/avatar_pointing.png`
- Create: `video/public/avatars/avatar_tablet.png`
- Create: `video/public/audio/scene1_hook.mp3`
- Create: `video/public/audio/scene2_rules.mp3`
- Create: `video/public/audio/scene3_ai.mp3`
- Create: `video/public/audio/scene4_outro.mp3`

**Interfaces:**
- Consumes: `edge_tts`, approved avatar images in conversation brain folder
- Produces: 4 scene audio tracks and 3 clean-cut avatar PNG assets in `video/public/`

- [ ] **Step 1: Write `scripts/generate_video_audio.py` using `edge_tts` to synthesize the 4 scene scripts**
- [ ] **Step 2: Execute `python scripts/generate_video_audio.py` and verify all 4 MP3 files are generated in `video/public/audio/`**
- [ ] **Step 3: Copy and process the 3 generated avatar images into `video/public/avatars/`**
- [ ] **Step 4: Write test script to verify all media files exist and have non-zero file sizes**

---

### Task 3: Scene Components & Kinetic Motion Design

**Files:**
- Create: `video/src/components/AvatarPose.tsx`
- Create: `video/src/components/KineticText.tsx`
- Create: `video/src/scenes/Scene1Hook.tsx`
- Create: `video/src/scenes/Scene2ErgonomicRules.tsx`
- Create: `video/src/scenes/Scene3AiVision.tsx`
- Create: `video/src/scenes/Scene4Outro.tsx`

**Interfaces:**
- Consumes: Assets from `video/public/`
- Produces: 4 individual React components renderable in Remotion

- [ ] **Step 1: Create `AvatarPose.tsx` with Remotion `spring()` animation for natural entrance and floating idle**
- [ ] **Step 2: Create `KineticText.tsx` for dynamic kinetic subtitle typography**
- [ ] **Step 3: Implement `Scene1Hook.tsx` (0s - 7s / frames 0-210) with danger warning and avatar bounce**
- [ ] **Step 4: Implement `Scene2ErgonomicRules.tsx` (7s - 18s / frames 210-540) with spinal angle meter and dos & don'ts**
- [ ] **Step 5: Implement `Scene3AiVision.tsx` (18s - 28s / frames 540-840) with MediaPipe AR HUD and inspection tablet**
- [ ] **Step 6: Implement `Scene4Outro.tsx` (28s - 35s / frames 840-1050) with OSHA compliance badge and thumbs-up call to action**

---

### Task 4: Main Composition & Audio-Visual Sync

**Files:**
- Modify: `video/src/Root.tsx`
- Create: `video/src/ErgonomicsVideo.tsx`

**Interfaces:**
- Consumes: Scenes 1-4, Audio tracks 1-4
- Produces: `ErgonomicsVideoComposition` in `Root.tsx` (1920x1080, 30fps, 1050 frames)

- [ ] **Step 1: Implement `ErgonomicsVideo.tsx` using `<Series>` or `<Sequence>` with exact frame offsets**
- [ ] **Step 2: Wire audio elements (`<Audio>`) synchronized to each scene's start frame**
- [ ] **Step 3: Register composition `ErgonomicsVideo` in `video/src/Root.tsx`**
- [ ] **Step 4: Run Remotion test render of a single frame (`npx remotion still ErgonomicsVideo out/test.png --frame=150`) to verify visual fidelity**

---

### Task 5: Multi-agent Parallel Render Engine & FFmpeg Stitcher

**Files:**
- Create: `scripts/render_parallel.py`

**Interfaces:**
- Consumes: `npx remotion render`, `ffmpeg`
- Produces: Multi-process chunk rendering into `video/out/chunks/` and final concatenated `video/out/ergonomics_avatar_video.mp4`

- [ ] **Step 1: Write `scripts/render_parallel.py` to calculate frame splits across CPU worker pools**
- [ ] **Step 2: Implement concurrent chunk rendering calling `npx remotion render ErgonomicsVideo video/out/chunks/chunk_N.mp4 --frames=start-end`**
- [ ] **Step 3: Implement automatic FFmpeg concat demuxer (`ffmpeg -f concat -safe 0 -i chunks.txt -c copy video/out/ergonomics_avatar_video.mp4`)**
- [ ] **Step 4: Execute `python scripts/render_parallel.py` and benchmark rendering speed**
- [ ] **Step 5: Verify the final output MP4 video plays smoothly with complete audio and visual continuity**
