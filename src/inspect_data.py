
from src.extract import extract_data

data = extract_data()

for name, df in data.items():
    print("\n" + "=" * 50)
    print(f"{name.upper()} DATA")
    print("=" * 50)

    print("\nColumns:")
    print(df.columns.tolist())

    print("\nFirst 3 rows:")
    print(df.head(3))
