from camera import CameraApp
from dotenv import load_dotenv
import os

if __name__ == '__main__':
    load_dotenv()
    s3_bucket_url = os.getenv('S3_BUCKET_URL')
    s3_bucket_name = os.getenv('S3_BUCKET')
    secret_access_key = os.getenv('SECRET_ACCESS_KEY')
    access_key_id = os.getenv('ACCESS_KEY_ID')

    app = CameraApp(
        duration_seconds=30,
        s3_bucket_url=s3_bucket_url,
        s3_bucket_name=s3_bucket_name,
        secret_access_key=secret_access_key,
        access_key_id=access_key_id
    )
    app.run()