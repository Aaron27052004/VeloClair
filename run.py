from app import create_app

app = create_app()

if __name__ == "__main__":
    # use_reloader=False : sinon Flask charge le graphe deux fois en mode debug.
    app.run(debug=True, use_reloader=False)
