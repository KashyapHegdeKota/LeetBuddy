import pandas as pd
import json
import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

# --- Configuration (Adjust these paths if needed) ---
CSV_FILE_PATH = 'progress_5.csv'  # Your new CSV file
OUTPUT_DIR = './dataset_snapshots/'      # Where to save the generated images
CHROME_DRIVER_PATH = './chromedriver.exe'      # Use './chromedriver.exe' on Windows
EDITOR_HTML_PATH = os.path.abspath('index.html') # The local editor page

# --- Selenium and Brave Browser Setup ---
options = Options()
# Set the path to your Brave browser executable (uncomment the line for your OS)
options.binary_location = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
# For Linux (path may vary):
# options.binary_location = "/usr/bin/brave-browser"

# For speed, run in headless mode (no visible browser window) after you've debugged
# options.add_argument("--headless")
options.add_argument("--window-size=1280,800") # Consistent window size

service = Service(executable_path=CHROME_DRIVER_PATH)
driver = webdriver.Chrome(service=service, options=options)


def set_editor_code(code_to_set):
    """Uses JavaScript to reliably set the code in the CodeMirror editor."""
    editor_element = driver.find_element(By.CLASS_NAME, 'CodeMirror')
    # Use JavaScript to set the value directly, which is faster and more reliable
    driver.execute_script("arguments[0].CodeMirror.setValue(arguments[1]);", editor_element, code_to_set)

def main():
    # 1. Load the dataset from the CSV file
    try:
        df = pd.read_csv(CSV_FILE_PATH)
    except FileNotFoundError:
        print(f"ERROR: The file '{CSV_FILE_PATH}' was not found. Make sure it's in the same directory.")
        return

    # 2. Iterate through each row (each problem) in the DataFrame
    for index, row in df.iterrows():
        problem_id = str(row['Problem_ID'])
        solution_code = str(row['Solution'])
        tutoring_guide_str = str(row['tutoring_guide'])

        print(f"Processing Problem ID: {problem_id} - {row['Title']}")

        # 3. Parse the JSON tutoring guide
        try:
            guide = json.loads(tutoring_guide_str)
            steps = guide.get('steps', [])
            if not steps:
                print(f"  > Skipping {problem_id}, no steps found in tutoring_guide.")
                continue
        except json.JSONDecodeError:
            print(f"  > Skipping {problem_id}, could not parse the tutoring_guide JSON.")
            continue
        
        # 4. Create a dedicated output directory for this problem's snapshots
        problem_output_dir = os.path.join(OUTPUT_DIR, problem_id)
        os.makedirs(problem_output_dir, exist_ok=True)
        
        # Open the local editor page for each new problem
        driver.get(f'file://{EDITOR_HTML_PATH}')
        time.sleep(1) # Wait for the editor to initialize

        # 5. Generate a snapshot for each step
        num_steps = len(steps)
        total_chars = len(solution_code)

        for i, step_data in enumerate(steps):
            step_id = step_data['step_id']
            
            # Calculate how much of the solution to type for this step
            progress_fraction = (i + 1) / num_steps
            chars_to_type = int(total_chars * progress_fraction)
            code_for_this_step = solution_code[:chars_to_type]

            # Set the editor's content and take a screenshot
            set_editor_code(code_for_this_step)
            time.sleep(0.5) # Allow a moment for rendering
            
            screenshot_path = os.path.join(problem_output_dir, f'step_{step_id:02}.png')
            driver.save_screenshot(screenshot_path)
            print(f"  > Saved snapshot: {screenshot_path}")

    driver.quit()
    print("\nData generation complete!")


if __name__ == "__main__":
    main()