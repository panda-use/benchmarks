import modal
from common.modal_image import build_runner_image

IMAGE_NAME = "stategraph-bench-runner-v1"


def main():
    app = modal.App.lookup("stategraph-bench-builder", create_if_missing=True)
    img = build_runner_image()
    with modal.enable_output():
        built = img.build(app=app)
    print(f"Built runner image id={built.object_id}")


if __name__ == "__main__":
    main()
