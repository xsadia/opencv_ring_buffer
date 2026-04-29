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

`main.py` loads the `.env` file and starts the camera app with a 30 second
rolling buffer:

```python
app = CameraApp(duration_seconds=30, ...)
```

Change `duration_seconds` in `main.py` to adjust how much recent footage is kept
before upload.

## Controls

- `Ctrl+C`: stop capture, encode the buffered footage, and upload it as
  `recording_YYYYMMDD_HHMMSS.mp4`
- `q`: quit without saving or uploading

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
