import os
import re
import netCDF4 as nc
import csv


def init_pass_cache_from_results(results_file='results.csv'):
    """
    Initialize pass cache dictionary from an existing results.csv file.
    
    Parameters:
    -----------
    results_file : str
        Path to the existing results CSV file
    
    Returns:
    --------
    pass_cache : dict
        Dictionary with pass numbers as keys and in_box flags as values
    """
    pass_cache = {}
    
    try:
        if not os.path.exists(results_file):
            print(f"Previous results file {results_file} not found. Starting with empty cache.")
            return pass_cache
            
        with open(results_file, 'r', newline='') as csvfile:
            reader = csv.reader(csvfile)
            
            # Skip header row
            header = next(reader, None)
            
            # Find column indices
            if header:
                try:
                    pass_idx = header.index("Pass Number")
                    in_box_idx = header.index("LatLon_inthebox")
                except ValueError:
                    # If column names don't match, assume standard order (column 1 and 2)
                    pass_idx = 1
                    in_box_idx = 2
            else:
                # No header, assume standard order
                pass_idx = 1
                in_box_idx = 2
            
            # Process data rows
            for row in reader:
                if len(row) > max(pass_idx, in_box_idx):
                    try:
                        pass_num = int(row[pass_idx])
                        in_box = int(row[in_box_idx])
                        
                        # Add to cache if not already present or if the value is 1
                        # This ensures we prefer "1" values in case of conflicts
                        if pass_num not in pass_cache or in_box == 1:
                            pass_cache[pass_num] = in_box
                    except (ValueError, IndexError):
                        # Skip rows that can't be parsed
                        continue
        
        print(f"Initialized pass cache with {len(pass_cache)} entries from {results_file}")
        in_region_count = sum(1 for flag in pass_cache.values() if flag == 1)
        print(f"Found {in_region_count} passes with points in the region")
        
    except Exception as e:
        print(f"Error reading previous results file: {e}")
        return {}
        
    return pass_cache

def check_data_in_box(product_type, cycle_start, cycle_end, lat_min, lat_max, lon_min, lon_max, base_dir='.', previous_results=None):
    """
    Check if any lat-lon combination in netCDF files falls within specified box.
    
    Parameters:
    -----------
    product_type : str
        The product type string used in filenames
    cycle_start : int
        Starting cycle number
    cycle_end : int
        Ending cycle number (inclusive)
    lat_min, lat_max : float
        Latitude boundaries
    lon_min, lon_max : float
        Longitude boundaries
    base_dir : str
        Base directory where cycle directories are located
    
    Returns:
    --------
    results : list of tuples
        Each tuple contains (cycle_num, pass_num, in_box_flag)
    """
    results = []

    # Initialize pass cache from previous results if provided
    if previous_results:
        pass_cache = init_pass_cache_from_results(previous_results)
    else:
        # If no previous results, start with empty cache
        # Dictionary to cache pass number results
        # Key: pass_num, Value: in_box flag (1 or 0)
        pass_cache = {}
    
    # Regular expression to extract cycle and pass numbers from filenames
    # Using the product_type parameter in the pattern
    file_pattern = re.compile(f"{product_type}_(\d{{3}})_(\d{{3}})_.*\.nc$")
    
    # Iterate through each cycle directory
    for cycle_num in range(cycle_start, cycle_end + 1):
        cycle_dir = os.path.join(base_dir, f"cycle_{cycle_num:03d}")
        
        # Print cycle number and directory path
        print(f"Processing cycle {cycle_num:03d}/{cycle_end:03d}, directory: {cycle_dir}")

        if not os.path.isdir(cycle_dir):
            print(f"Warning: Directory {cycle_dir} not found. Skipping.")
            continue

        # Count files that match the pattern
        files_in_dir = [f for f in os.listdir(cycle_dir) if file_pattern.search(f)]
        print(f"Found {len(files_in_dir)} matching files in cycle {cycle_num:03d}")
        
        # Iterate through files in the cycle directory
        cached_count = 0
        total_files = len(files_in_dir)
        
        for file_index, filename in enumerate(files_in_dir, 1):
            # Print progress for current file
            print(f"Processing file {file_index}/{total_files}: {filename}")
            
            match = file_pattern.search(filename)
            if match:
                file_cycle_num = int(match.group(1))
                pass_num = int(match.group(2))
                
                # Skip if cycle number in filename doesn't match directory cycle number
                if file_cycle_num != cycle_num:
                    print(f"Warning: Cycle mismatch in {filename}. Expected {cycle_num}, got {file_cycle_num}.")
                    continue
                
                # Check if this pass number is already in our cache
                if pass_num in pass_cache:
                    # Use the cached result instead of rechecking the file
                    in_box = pass_cache[pass_num]
                    results.append((cycle_num, pass_num, in_box))
                    cached_count += 1
                    continue
                # Process the netCDF file
                file_path = os.path.join(cycle_dir, filename)
                try:
                    with nc.Dataset(file_path, 'r') as dataset:
                        # Get latitude and longitude data
                        lats = dataset.variables['latitude'][:]
                        lons = dataset.variables['longitude'][:]
                        depth = dataset.variables['depth_or_elevation'][:]
                        
                       ## # Check if any point is within the box
                       ## in_box = 0
                       ## for lat, lon in zip(lats.flatten(), lons.flatten()):
                       ##     if lat_min <= lat <= lat_max and lon_min <= lon <= lon_max:
                       ##         in_box = 1
                       ##         break
                       # Faster method with depth check

                        in_box = 0
                        mask = (
                            (lats >= lat_min) & (lats <= lat_max) &
                            (lons >= lon_min) & (lons <= lon_max) &
                            (depth < 0)
                        )
                           
                        in_box = int(mask.any())  # 1 if any True, else 0
                        # Store result in cache for future use
                        pass_cache[pass_num] = in_box
                        results.append((cycle_num, pass_num, in_box))
                except Exception as e:
                    print(f"Error processing {file_path}: {e}")

        print(f"Used cache for {cached_count} files in this cycle")
    
    # Print cache statistics
    total_unique_passes = len(pass_cache)
    passes_in_box = sum(1 for flag in pass_cache.values() if flag == 1)
    print(f"Cache summary: {passes_in_box} out of {total_unique_passes} unique passes have data in the specified region")
       


    return results


def save_results_to_csv(results, output_file='results.csv'):
    """Save results to a CSV file"""
    if output_file == 'results.csv':
       # New file
       with open(output_file, 'w', newline='') as csvfile:
           writer = csv.writer(csvfile)
           writer.writerow(["Cycle Number", "Pass Number", "LatLon_inthebox"])
           for row in results:
               writer.writerow(row)
    else:
       # Existing file
       with open(output_file, 'a', newline='') as csvfile:
          writer = csv.writer(csvfile)
          for row in results:
             writer.writerow(row)
    print(f"Results saved to {output_file}")

# Example usage
if __name__ == "__main__":
    # Define product type
    PRODUCT_TYPE = "SWOT_L2_LR_SSH_Expert"  # Update this to your actual product type
    
    # Define your lat-lon box
    LAT_MIN, LAT_MAX = 17.0, 32.0  # Example: equatorial region
    LON_MIN, LON_MAX = 260.0, 282.0  # Example: western Pacific
    
    # Define cycle range
    CYCLE_START = 3
    CYCLE_END = 10
    
    # Base directory where cycle directories are located
    BASE_DIR = "/scratch/group/sat.ocean.lab/swot/expert"  # Update this to your data path
    
    # Path to previous results file (from first 5 cycles)
    PREVIOUS_RESULTS = "results_cycles_01-10.csv" # if none, comment this out, do not use "results.csv"

    # Run the check with product_type as the first argument
    try:
        PREVIOUS_RESULTS
    except:
        results = check_data_in_box(PRODUCT_TYPE, CYCLE_START, CYCLE_END, LAT_MIN, LAT_MAX, 
           LON_MIN, LON_MAX, BASE_DIR )
        # Save results
        save_results_to_csv(results)
    else:
        results = check_data_in_box(PRODUCT_TYPE, CYCLE_START, CYCLE_END, LAT_MIN, LAT_MAX, 
           LON_MIN, LON_MAX, BASE_DIR, PREVIOUS_RESULTS )
        # Save results
        save_results_to_csv(results, PREVIOUS_RESULTS )
    
    
    # Print summary
    total_files = len(results)
    files_in_box = sum(1 for _, _, flag in results if flag == 1)
    print(f"Found {files_in_box} out of {total_files} files with data in the specified region.")
