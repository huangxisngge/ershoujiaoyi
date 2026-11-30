from pathlib import Path

from flask_sqlalchemy import SQLAlchemy
from qiniu import Auth, put_data

db = SQLAlchemy()


class ImageStorage:
    """Upload images to Qiniu when configured, otherwise keep them locally."""

    def init_app(self, app):
        self.static_folder = Path(app.static_folder)
        self.upload_folder = self.static_folder / "uploads"
        self.upload_folder.mkdir(parents=True, exist_ok=True)
        self.access_key = app.config.get("QINIU_ACCESS_KEY", "")
        self.secret_key = app.config.get("QINIU_SECRET_KEY", "")
        self.bucket_name = app.config.get("QINIU_BUCKET_NAME", "")
        self.public_url = app.config.get("QINIU_URL", "/static/uploads/")

    def save(self, data, filename):
        filename = Path(filename).name
        if self.access_key and self.secret_key and self.bucket_name:
            auth = Auth(self.access_key, self.secret_key)
            token = auth.upload_token(self.bucket_name, filename, 3600)
            _, response = put_data(token, filename, data)
            if response.status_code != 200:
                raise RuntimeError(
                    "Qiniu upload failed: {} {}".format(
                        response.status_code, response.text_body
                    )
                )
            return self.public_url + filename

        target = self.upload_folder / filename
        target.write_bytes(data)
        return self.public_url + filename


qiniu_store = ImageStorage()
