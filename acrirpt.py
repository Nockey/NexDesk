import pathlib
import os

# --- Configuration ---

# 1. Set the folder you want to search.
#    (e.g., 'backend' to search your backend code)
SEARCH_DIRECTORY = 'backend'

# 2. Set the name of the 'notepad' file you want to create.
OUTPUT_FILE = 'all_python_code.txt'

# 3. List any folder names you want to skip.
EXCLUDE_DIRS = {'venv', '.venv', '__pycache__', 'node_modules', '.git'}

# --- End Configuration ---

def main():
    """
    Finds all .py files in the SEARCH_DIRECTORY, skipping EXCLUDE_DIRS,
    and combines them into the OUTPUT_FILE.
    """
    try:
        search_path = pathlib.Path(SEARCH_DIRECTORY)
        if not search_path.is_dir():
            print(f"Error: Directory '{SEARCH_DIRECTORY}' not found.")
            print("Please update the 'SEARCH_DIRECTORY' variable in this script.")
            return

        print(f"Starting to traverse '{search_path.resolve()}'...")
        file_count = 0

        with open(OUTPUT_FILE, 'w', encoding='utf-8') as outfile:
            # Use rglob to find all .py files recursively
            for py_file in search_path.rglob('*.py'):
                
                # Check if any part of the file's path is in the exclude list
                if any(part in EXCLUDE_DIRS for part in py_file.parts):
                    continue
                
                # Get the relative path for the header
                try:
                    relative_path = py_file.relative_to(search_path).as_posix()
                except ValueError:
                    # This can happen if search_path is '.' and py_file is absolute
                    relative_path = py_file.as_posix()

                # Format the header as you requested
                header = f"/{SEARCH_DIRECTORY}/{relative_path}"
                
                # Write a clear separator and the file path
                outfile.write("=" * 80 + "\n")
                outfile.write(f"FILE: {header}\n")
                outfile.write("=" * 80 + "\n\n")
                
                # Try to read and write the file content
                try:
                    content = py_file.read_text(encoding='utf-8')
                    outfile.write(content)
                    outfile.write("\n\n")
                    file_count += 1
                except Exception as e:
                    outfile.write(f"[Error reading file {py_file}: {e}]\n\n")

        print(f"\nDone. Processed {file_count} Python files.")
        print(f"All code has been combined into: '{os.path.abspath(OUTPUT_FILE)}'")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    main()
