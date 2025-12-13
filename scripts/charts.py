import pandas as pd
import matplotlib.pyplot as plt
import os

# Foldery
input_dir = "results"
output_dir = "results/charts"

os.makedirs(output_dir, exist_ok=True)

# Kolory
color_simple = "#2ecc71"      # zielony
color_medium = "#e67e22"      # pomarańczowy
color_complex = "#e74c3c"     # czerwony

# Pobierz wszystkie pliki CSV związane z operacjami
files = [f for f in os.listdir(input_dir) if f.endswith("_benchmark.csv")]

for file in files:
    operation = file.split("_")[0]     # delete / insert / update
    if operation == "select":
        continue
    csv_path = os.path.join(input_dir, file)

    df = pd.read_csv(csv_path)

    for _, row in df.iterrows():
        db = row["database"]

        labels = ["simple", "medium", "complex"]
        values = [row["simple"], row["medium"], row["complex"]]
        colors = [color_simple, color_medium, color_complex]

        plt.figure()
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

        plt.title(f"{db} {operation.upper()}")
        plt.xlabel("Query Type")
        plt.ylabel("Execution Time (ms)")
        plt.tight_layout()

        filename = f"{db}_{operation}.png"
        plt.savefig(os.path.join(output_dir, filename))
        plt.close()

print("Wszystkie wykresy zostały wygenerowane w folderze results/charts/")
