import pandas as pd
import google.generativeai as genai
import json
import time
from typing import Dict, Any
import random

genai.configure(api_key="AIzaSyCv5HcCvk6i3v2JAo63cuYR4xOGBdC8MaI")
model = genai.GenerativeModel("gemini-2.5-flash-lite")

def create_tutoring_prompt(problem_title: str, solution: str) -> str:
    return f"""
    System Prompt: You are an expert Computer Science professor specializing in data structures and algorithms. You are tutoring a student on a LeetCode problem. Your goal is to guide them to the optimal solution using the Socratic method. DO NOT give away the final code.

    Problem Title: {problem_title}
    
    Optimal Solution Code:
    {solution}
    
    Based on the problem title and the optimal solution, generate a step-by-step tutoring guide in JSON format. Start by acknowledging the brute-force approach, explain its time complexity, and then guide the student towards the more optimal solution with a series of hints and questions.

    Output JSON format:
    {{
        "steps": [
            {{
                "step_id": 1,
                "hint": "A straightforward way to start is the brute-force approach. How could you approach this problem initially?",
                "relevant_code_snippet": ""
            }}
        ]
    }}
    """

def load_and_merge_data():
    """Load and merge the problem titles with solutions"""
    
    # Load both CSV files
    solutions_df = pd.read_csv("./dataset/database.csv")
    problems_df = pd.read_csv("./dataset/Leetcode.csv")

    # Clean up solutions dataframe
    solutions_df = solutions_df.drop(columns=['Unnamed: 0'])  # Remove index column
    solutions_df = solutions_df.rename(columns={'Question': 'Problem_ID', 'Answer': 'Solution'})
    
    # Rename problems dataframe
    problems_df = problems_df.rename(columns={'ID': 'Problem_ID'})
    
    # Merge the dataframes
    merged_df = pd.merge(problems_df, solutions_df, on='Problem_ID', how='inner')
    
    print(f"Successfully merged data: {len(merged_df)} problems with solutions")
    print("Sample data:")
    for i in range(3):
        row = merged_df.iloc[i]
        print(f"  Problem {row['Problem_ID']}: {row['Title']}")
    
    return merged_df

def process_with_rate_limiting():
    """Process the merged data with rate limiting"""
    
    # Load and merge the data
    df = load_and_merge_data()
    
    if df is None or len(df) == 0:
        print("No data to process!")
        return
    
    # Check for existing progress
    start_index = 0
    tutoring_guides = []
    
    import os
    progress_files = [f for f in os.listdir('.') if f.startswith('progress_') and f.endswith('.csv')]
    if progress_files:
        latest_progress = max(progress_files, key=lambda x: int(x.split('_')[1].split('.')[0]))
        print(f"Found existing progress: {latest_progress}")
        existing_df = pd.read_csv(latest_progress)
        start_index = len(existing_df)
        tutoring_guides = existing_df['tutoring_guide'].tolist()
        print(f"Resuming from row {start_index}")
    
    # Process remaining rows
    for index in range(start_index, len(df)):
        row = df.iloc[index]
        print(f"Processing row {index + 1}/{len(df)}")
        
        problem_title = row['Title']
        solution_code = row['Solution']
        
        print(f"  Problem: {problem_title}")
        print(f"  Solution preview: {solution_code[:50]}...")
        
        prompt = create_tutoring_prompt(problem_title, solution_code)

        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                response = model.generate_content(prompt)
                response_text = response.text.strip()
                
                # Extract JSON
                if "```json" in response_text:
                    json_start = response_text.find("```json") + 7
                    json_end = response_text.find("```", json_start)
                    json_text = response_text[json_start:json_end].strip()
                else:
                    start_idx = response_text.find("{")
                    end_idx = response_text.rfind("}") + 1
                    json_text = response_text[start_idx:end_idx]
                
                tutoring_guide = json.loads(json_text)
                tutoring_guides.append(json.dumps(tutoring_guide))
                print("  ✓ Successfully generated tutoring guide")
                break
                
            except Exception as e:
                retry_count += 1
                if "429" in str(e) or "quota" in str(e).lower():
                    wait_time = min(60 * retry_count, 300)  # Exponential backoff, max 5 min
                    print(f"  Rate limit hit. Waiting {wait_time} seconds... (Attempt {retry_count}/{max_retries})")
                    time.sleep(wait_time)
                else:
                    print(f"  Error processing row {index}: {e}")
                    tutoring_guides.append(json.dumps({"error": str(e)}))
                    break
        
        if retry_count >= max_retries:
            print(f"  Failed to process row {index} after {max_retries} attempts")
            tutoring_guides.append(json.dumps({"error": "Max retries exceeded"}))

        # Rate limiting: 15 requests per minute = 4 seconds between requests
        sleep_time = 4 + random.uniform(0.5, 1.5)
        time.sleep(sleep_time)

        # Save progress every 50 rows
        if (index + 1) % 5 == 0:
            temp_df = df.iloc[:index + 1].copy()
            temp_df['tutoring_guide'] = tutoring_guides
            temp_df.to_csv(f"progress_{index + 1}.csv", index=False)
            print(f"  💾 Saved progress: {index + 1}/{len(df)} rows completed")
            
            # Longer break every 50 requests
            print("  Taking a 30-second break...")
            time.sleep(30)

    # Final save
    final_df = df.copy()
    final_df['tutoring_guide'] = tutoring_guides
    final_df.to_csv("final_tutoring_guides.csv", index=False)
    print("🎉 Processing complete!")

if __name__ == "__main__":
    process_with_rate_limiting()