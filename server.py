"""Flask 웹 서버 진입점 + ngrok 터널링."""

import argparse

from flask import Flask, send_from_directory

from modules.storage import ensure_data_dir
from api import register_blueprints


def create_app():
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024  # 200MB

    register_blueprints(app)

    @app.route("/")
    def index():
        return send_from_directory("templates", "index.html")

    return app


def main():
    parser = argparse.ArgumentParser(description="Pattern Book 웹 서버")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--tunnel", action="store_true", help="ngrok 터널 활성화")
    args = parser.parse_args()

    ensure_data_dir()

    app = create_app()

    if args.tunnel:
        try:
            from pyngrok import ngrok
            public_url = ngrok.connect(args.port)
            print(f"\n  ngrok 터널 활성화: {public_url}\n")
        except ImportError:
            print("pyngrok가 설치되지 않았습니다: pip install pyngrok")
            return

    print(f"\n  서버 시작: http://localhost:{args.port}\n")
    app.run(host="0.0.0.0", port=args.port, debug=False)


if __name__ == "__main__":
    main()
