from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import modelform_factory
from django.test import SimpleTestCase
from PIL import Image

from .models import ProjectImage, SliderPoster, Team


class ImageUploadValidationTests(SimpleTestCase):
    @staticmethod
    def png_bytes():
        buffer = BytesIO()
        Image.new("RGB", (1, 1), color="red").save(buffer, format="PNG")
        return buffer.getvalue()

    def test_image_fields_accept_valid_images_and_reject_unlisted_extensions(self):
        for model, field_name in (
            (ProjectImage, "image"),
            (SliderPoster, "slider_image"),
            (Team, "photo"),
        ):
            with self.subTest(model=model.__name__, field=field_name):
                form_class = modelform_factory(model, fields=(field_name,))
                valid_image = SimpleUploadedFile(
                    "valid.png", self.png_bytes(), content_type="image/png"
                )
                self.assertTrue(form_class(files={field_name: valid_image}).is_valid())

                unsupported_extension = SimpleUploadedFile(
                    "invalid.svg", self.png_bytes(), content_type="image/png"
                )
                invalid_form = form_class(
                    files={field_name: unsupported_extension}
                )
                self.assertFalse(invalid_form.is_valid())
