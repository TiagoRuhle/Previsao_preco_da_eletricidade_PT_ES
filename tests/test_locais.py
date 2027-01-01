from src.locais import ler_locais


def test_ler_locais(tmp_path):
    caminho = tmp_path / "locais.csv"
    caminho.write_text("nome,latitude,longitude\nlisboa,38.72,-9.14\nporto,41.15,-8.61\n")

    locais = ler_locais(caminho)

    assert locais == {"lisboa": (38.72, -9.14), "porto": (41.15, -8.61)}
