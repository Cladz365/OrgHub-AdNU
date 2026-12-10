import click
from flask import Flask
from flask_migrate import Migrate
from config import Config
from extensions import db, bcrypt
from routes import register_blueprints

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    migrate = Migrate(app, db)

    db.init_app(app)
    bcrypt.init_app(app)

    register_blueprints(app)
    register_cli_commands(app)

    return app


def register_cli_commands(app):
    @app.cli.command("create-moderator")
    @click.option("--name", prompt="Full name", help="Moderator full name")
    @click.option("--email", prompt="Email", help="Moderator email address")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True, help="Moderator password")
    def create_moderator_command(name, email, password):
        from services.auth_service import AuthService

        success, result = AuthService.create_moderator(name, email, password)
        if success:
            click.echo(f"Moderator account created for {result.email}.")
        else:
            click.echo(f"Error: {result}", err=True)

app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)