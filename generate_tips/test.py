import pandas as pd

# Simple test to check the data
def test_data():
    print("Loading solutions CSV...")
    solutions_df = pd.read_csv("./dataset/database.csv")
    print("Solutions shape:", solutions_df.shape)
    print("Solutions columns:", list(solutions_df.columns))
    
    print("\nLoading problems CSV...")
    problems_df = pd.read_csv("./dataset/Leetcode.csv")
    print("Problems shape:", problems_df.shape)
    print("Problems columns:", list(problems_df.columns))
    
    print("\nFirst 3 rows of solutions:")
    for i in range(3):
        row = solutions_df.iloc[i]
        print(f"Row {i}: Question={row['Question']}, Answer preview={str(row['Answer'])[:50]}...")
    
    print("\nFirst 3 rows of problems:")
    for i in range(3):
        row = problems_df.iloc[i]
        print(f"Row {i}: ID={row['ID']}, Title={row['Title']}")

if __name__ == "__main__":
    test_data()