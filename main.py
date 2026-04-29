import argparse
import os

from camera import CameraApp
from dotenv import load_dotenv


def parse_camera_source(value):
    if value is None:
        return None

    if value.isdigit():
        return int(value)

    return value


def parse_args():
    parser = argparse.ArgumentParser(
        description="Capture recent webcam footage and upload the buffered MP4 to S3."
    )
    parser.add_argument(
        "--camera",
        help=(
            "Camera source to open. Use a device index like 0 or 1, or an IP "
            "camera/stream URL such as rtsp://..., http://..., or https://.... "
            "Defaults to the first available local camera."
        ),
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=30,
        help="Seconds of recent footage to keep in memory before saving. Default: 30.",
    )
    parser.add_argument(
        "--buffer-size",
        type=int,
        help=(
            "Maximum number of frames in the ring buffer. Defaults to twice the "
            "measured FPS multiplied by --duration."
        ),
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without opening an OpenCV preview window.",
    )
    args = parser.parse_args()

    if args.duration <= 0:
        parser.error("--duration must be greater than 0")

    if args.buffer_size is not None and args.buffer_size <= 0:
        parser.error("--buffer-size must be greater than 0")

    return args


if __name__ == '__main__':
    args = parse_args()
    load_dotenv()
    s3_bucket_url = os.getenv('S3_BUCKET_URL')
    s3_bucket_name = os.getenv('S3_BUCKET')
    secret_access_key = os.getenv('SECRET_ACCESS_KEY')
    access_key_id = os.getenv('ACCESS_KEY_ID')

    app = CameraApp(
        duration_seconds=args.duration,
        buffer_size=args.buffer_size,
        camera_source=parse_camera_source(args.camera),
        headless=args.headless,
        s3_bucket_url=s3_bucket_url,
        s3_bucket_name=s3_bucket_name,
        secret_access_key=secret_access_key,
        access_key_id=access_key_id
    )
    app.run()
