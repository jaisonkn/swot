import csv

def extract_passes_in_box(results_file='results.csv'):
    """
    Read the results CSV file and print all pass numbers that have points
    within the specified region (LatLon_inthebox = 1).
    
    Parameters:
    -----------
    results_file : str
        Path to the results CSV file
    """
    pass_numbers = set()  # Use a set to avoid duplicates
    
    try:
        with open(results_file, 'r', newline='') as csvfile:
            reader = csv.reader(csvfile)
            
            # Skip header row
            next(reader, None)
            
            # Process data rows
            for row in reader:
                if len(row) >= 3:  # Ensure row has at least 3 columns
                    cycle_num = row[0]
                    pass_num = row[1]
                    in_box = row[2]
                    
                    # Check if this pass has points in the region
                    if in_box == '1':
                        pass_numbers.add(pass_num)
        
        # Print results
        if pass_numbers:
            print("Pass numbers with points in the specified region:")
            sorted_passes = sorted(pass_numbers, key=int)
            for pass_num in sorted_passes:
                print(pass_num)
            print(f"\nFound {len(pass_numbers)} unique passes with points in the region.")
        else:
            print("No passes found with points in the specified region.")
            
    except FileNotFoundError:
        print(f"Error: File '{results_file}' not found.")
    except Exception as e:
        print(f"Error processing file: {e}")

# Execute the program
if __name__ == "__main__":
    # You can specify a different filename if needed
    extract_passes_in_box('results_cycles_01-10.csv')
