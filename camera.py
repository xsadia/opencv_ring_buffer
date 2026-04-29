import cv2 as cv
import subprocess
import signal
import time
from datetime import datetime
from ring_buffer import RingBuffer
import boto3 

class CameraApp:
    def __init__(
        self, duration_seconds=10,
        buffer_size=None,
        camera_source=None,
        headless=False,
        s3_bucket_url='',
        s3_bucket_name='',
        secret_access_key='',
        access_key_id=''
    ):
        self.cap = None
        self.running = True
        self.cleanup_done = False
        self.frames_saved = False
        self.save_on_exit = True
        self.duration_seconds = duration_seconds
        self.buffer_size = buffer_size
        self.camera_source = camera_source
        self.headless = headless
        self.actual_recorded_duration = 0
        self.s3_bucket_url = s3_bucket_url
        self.s3_bucket_name = s3_bucket_name
        self.secret_access_key = secret_access_key
        self.access_key_id = access_key_id
        
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        if not self.cleanup_done:
            print(f"\nReceived signal. Saving frames...")
            self.running = False
    
    def save_frames_to_video(self, frames, output_filename, fps):
        if not frames:
            print("No frames to save")
            return False
        
        height, width = frames[0].shape[:2]
        
        cmd = [
        'ffmpeg', '-y',
        '-f', 'rawvideo',
        '-vcodec', 'rawvideo',
        '-pix_fmt', 'bgr24',
        '-s', f'{width}x{height}',
        '-r', str(fps),
        '-i', '-',
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-preset', 'fast',
        '-crf', '23',
        '-movflags', 'frag_keyframe+empty_moov',
        '-f', 'mp4',
        '-'
        ]
        
        try:
            process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            
            for frame in frames:
                process.stdin.write(frame.tobytes())
            
            video_bytes, _ = process.communicate()
            s3 = boto3.client(
                service_name='s3',
                endpoint_url=self.s3_bucket_url,
                aws_access_key_id=self.access_key_id,
                aws_secret_access_key=self.secret_access_key,
                region_name='auto'
            )

            s3.put_object(
                Bucket=self.s3_bucket_name,
                Key=output_filename,
                Body=video_bytes,
                ContentType='video/mp4'
            )
            
            print(f"Video saved: {output_filename}")
            return True
            
        except Exception as e:
            print(f"Error saving video: {e}")
            return False
    
    def measure_actual_fps(self, duration=2.0):
        start_time = time.monotonic()
        frame_count = 0
        
        while time.monotonic() - start_time < duration:
            ret, _ = self.cap.read()
            if ret:
                frame_count += 1
        
        elapsed = time.monotonic() - start_time
        return frame_count / elapsed if elapsed > 0 else 30

    def open_camera(self):
        if self.camera_source is not None:
            cap = cv.VideoCapture(self.camera_source)
            if cap.isOpened():
                return cap

            print(f"Failed to open camera source: {self.camera_source}")
            cap.release()
            return None

        for index in range(10):
            cap = cv.VideoCapture(index)
            if cap.isOpened():
                print(f"Using camera index {index}")
                return cap

            cap.release()

        print("Failed to find an available camera")
        return None

    def prune_old_frames(self, now):
        cutoff = now - self.duration_seconds

        while True:
            oldest = self.ring_buffer.peek_oldest()
            if oldest is None or oldest[0] >= cutoff:
                return

            self.ring_buffer.dequeue()

    def get_buffered_frames_and_fps(self):
        entries = self.ring_buffer.get_all_frames()
        if not entries:
            return [], 30, 0

        frames = [frame for _, frame in entries]
        if len(entries) < 2:
            fps = self.actual_fps if self.actual_fps > 0 else 30
            return frames, fps, 0

        buffered_duration = entries[-1][0] - entries[0][0]
        target_duration = min(self.duration_seconds, self.actual_recorded_duration)
        if target_duration <= 0:
            target_duration = buffered_duration

        if target_duration <= 0:
            fps = self.actual_fps if self.actual_fps > 0 else 30
        else:
            fps = len(frames) / target_duration

        return frames, fps, buffered_duration
    
    def cleanup(self):
        if self.cleanup_done:
            return
        
        self.cleanup_done = True
        
        if not self.save_on_exit:
            if self.cap is not None:
                self.cap.release()

            if not self.headless:
                cv.destroyAllWindows()
            return

        frames, output_fps, buffered_duration = self.get_buffered_frames_and_fps()
        
        if frames and not self.frames_saved:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"recording_{timestamp}.mp4"
            output_duration = len(frames) / output_fps if output_fps > 0 else 0
            print(
                f"Saving {len(frames)} frames from {buffered_duration:.2f}s buffer "
                f"at {output_fps:.2f} fps (~{output_duration:.2f}s video)"
            )
            self.save_frames_to_video(frames, filename, output_fps)
            self.frames_saved = True
        
        if self.cap is not None:
            self.cap.release()
        
        if not self.headless:
            cv.destroyAllWindows()
    
    def run(self, buffer_size=None):
        self.cap = self.open_camera()
        if self.cap is None:
            return
        
        print("Measuring actual capture FPS...")
        self.actual_fps = self.measure_actual_fps(duration=2.0)
        if self.actual_fps <= 0:
            self.actual_fps = 30
        print(f"Measured FPS: {self.actual_fps:.1f}")
        
        effective_buffer_size = buffer_size or self.buffer_size
        if effective_buffer_size is None:
            effective_buffer_size = max(1, int(self.actual_fps * self.duration_seconds * 2))
        self.buffer_size = effective_buffer_size
        
        self.ring_buffer = RingBuffer(self.buffer_size)
        
        print(f"Buffer size: {self.buffer_size} frames (~{self.buffer_size/self.actual_fps:.1f} seconds)")
        if self.headless:
            print("Headless mode enabled. Press Ctrl+C to save video")
        else:
            print("Press Ctrl+C to save video, press 'q' to quit without saving")
        
        start_time = time.monotonic()
        frame_count = 0
        
        try:
            while self.running:
                ret, frame = self.cap.read()
                if not ret:
                    print("Failed to receive frame")
                    break
                
                now = time.monotonic()
                self.ring_buffer.enqueue((now, frame.copy()))
                self.prune_old_frames(now)
                frame_count += 1
                
                if not self.headless:
                    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
                    cv.imshow('frame', gray)

                    if cv.waitKey(1) == ord('q'):
                        print("Exiting without saving")
                        self.save_on_exit = False
                        self.running = False
                        break
                    
        except Exception as e:
            print(f"Error: {e}")
        finally:
            elapsed = time.monotonic() - start_time
            self.actual_recorded_duration = elapsed
            run_fps = frame_count / elapsed if elapsed > 0 else 0
            print(f"\nRecorded {frame_count} frames in {elapsed:.1f} seconds ({run_fps:.1f} fps)")
            self.cleanup()
