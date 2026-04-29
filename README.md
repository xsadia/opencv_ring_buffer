# OpenCV Ring Buffer POC

Python proof of concept that captures frames from the default webcam, keeps only
the latest footage in memory, and uploads the buffered clip to S3-compatible
object storage when the process exits.

## Requirements

- Python 3.12+
- `uv`
- `ffmpeg` available on your `PATH`
- A working webcam
- S3-compatible object storage credentials

## Setup

Install dependencies with `uv`:

```bash
uv sync
```

Create a `.env` file with the storage endpoint and credentials:

```dotenv
S3_BUCKET_URL=https://your-s3-compatible-endpoint
S3_BUCKET=your-bucket-name
ACCESS_KEY_ID=your-access-key-id
SECRET_ACCESS_KEY=your-secret-access-key
```

## Run

```bash
uv run python main.py
```

By default, the app uses the first available local camera and keeps a 30 second
rolling buffer. You can override the capture settings with CLI flags:

```bash
uv run python main.py --duration 60 --camera 1
```

Run without an OpenCV preview window:

```bash
uv run python main.py --headless
```

Use an IP camera or stream URL:

```bash
uv run python main.py --camera rtsp://user:password@192.168.1.50:554/stream1 --headless
```

Available flags:

- `--camera`: local camera index, video path, or stream URL. If omitted, the app
  scans local camera indexes and uses the first one it can open.
- `--duration`: seconds of recent footage to keep in memory. Defaults to `30`.
- `--buffer-size`: maximum number of frames in the ring buffer. By default this
  is calculated from the measured FPS and duration.
- `--headless`: skip the OpenCV preview window.

## Controls

- `Ctrl+C`: stop capture, encode the buffered footage, and upload it as
  `recording_YYYYMMDD_HHMMSS.mp4`
- `q`: quit without saving or uploading. Only available when not running
  headless.

## How It Works

On startup, the app measures the actual webcam capture FPS for two seconds and
uses that value to size the ring buffer. Each captured frame is stored with a
monotonic timestamp. Frames older than `duration_seconds` are pruned as new
frames arrive, so memory usage stays bounded.

When saving, the buffered frames are piped to `ffmpeg` as raw BGR frames.
`ffmpeg` encodes MP4 bytes to stdout, and the app uploads those bytes with
`boto3.put_object` using `ContentType=video/mp4`.

The app prints save diagnostics like:

```text
Saving 420 frames from 29.96s buffer at 14.00 fps (~30.00s video)
```

## Files

- `main.py`: loads environment variables and starts `CameraApp`
- `camera.py`: camera loop, timestamp pruning, MP4 encoding, and S3 upload
- `ring_buffer.py`: fixed-size ring buffer implementation
- `pyproject.toml`: Python version and package dependencies
