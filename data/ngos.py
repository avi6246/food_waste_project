import pandas as pd

# Load NGOs data from CSV
def load_ngos():
    try:
        ngos_df = pd.read_csv("sample_ngos.csv")
        ngos = ngos_df.to_dict(orient="records")
        return ngos
    except Exception as e:
        return [{"Error": str(e)}]

# Get NGOs list
def get_ngos():
    return load_ngos()

if __name__ == "__main__":
    ngos = get_ngos()
    for ngo in ngos[:10]:  # Print first 10 NGOs only
        print(ngo)
