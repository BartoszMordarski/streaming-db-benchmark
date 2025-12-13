import pandas as pd
import matplotlib.pyplot as plt
import os

# Ścieżka do folderu wynikowego
output_dir = "results/charts"

# Tworzenie folderów jeśli nie istnieją
os.makedirs(output_dir, exist_ok=True)

# Wczytaj CSV
df = pd.read_csv("results/select_benchmark.csv")

# Kolory dla SQL
color_simple = "#2ecc71"      # zielony
color_medium = "#e67e22"      # pomarańczowy
color_complex = "#e74c3c"     # czerwony

# Kolory dla NoSQL (A jaśniejszy, B ciemniejszy)
color_simple_A = "#58d68d"
color_simple_B = "#239b56"

color_medium_A = "#f5b041"
color_medium_B = "#ca6f1e"

color_complex_A = "#f1948a"
color_complex_B = "#943126"

for _, row in df.iterrows():
    db = row["database"]

    plt.figure()

    # SQL databases
    if db in ["PostgreSQL", "MySQL"]:
        labels = ["simple", "medium", "complex"]
        values = [row["simple"], row["medium"], row["complex"]]
        colors = [color_simple, color_medium, color_complex]

        bars = plt.bar(labels, values, color=colors)

        for bar in bars:
            height = bar.get_height()
            plt.text(
                bar.get_x() + bar.get_width() / 2,
                height,
                f"{height:.2f} ms",
                ha='center',
                va='bottom',
                fontsize=9
            )
        plt.title(f"{db} SELECT")
        plt.xlabel("Query Type")
        plt.ylabel("Execution Time (ms)")
        plt.tight_layout()

        plt.savefig(f"{output_dir}/{db}_benchmark_select.png")
        plt.close()

    # NoSQL databases
    else:
        labels = [
            "simple_a", "simple_b",
            "medium_a", "medium_b",
            "complex_a", "complex_b"
        ]

        values = [row[l] for l in labels]

        colors = [
            color_simple_A, color_simple_B,
            color_medium_A, color_medium_B,
            color_complex_A, color_complex_B
        ]

        bars = plt.bar(labels, values, color=colors)

        for bar in bars:
            height = bar.get_height()
            plt.text(
                bar.get_x() + bar.get_width() / 2,
                height,
                f"{height:.2f} ms",
                ha='center',
                va='bottom',
                fontsize=9
            )
        plt.title(f"{db} SELECT")
        plt.xlabel("Query Variant")
        plt.ylabel("Execution Time (ms)")
        plt.tight_layout()

        plt.savefig(f"{output_dir}/{db}_benchmark_select.png")
        plt.close()

print("Wykresy zostały zapisane w folderze results/charts/")
