from flask import Blueprint, render_template, request, jsonify
import time
from modules.database import get_db_connection

sorting_searching_bp = Blueprint('sorting_searching', __name__, template_folder='../../templates')

@sorting_searching_bp.route('/sorting-searching', methods=['GET'])
def sort_search_page():
    """Renders the algorithm visualizer dashboard, seeding current student IDs."""
    conn = get_db_connection()
    cursor = conn.cursor()
    # Fetch student IDs to pre-fill the form
    students = cursor.execute("SELECT student_id FROM students ORDER BY rowid").fetchall()
    student_ids = [s['student_id'] for s in students]
    conn.close()
    
    # Pre-fill custom list with database values or placeholders
    default_list = ", ".join(student_ids) if student_ids else "USN105, USN102, USN108, USN101, USN103"
    return render_template('sorting_searching.html', default_list=default_list)

@sorting_searching_bp.route('/sorting-searching/run', methods=['POST'])
def run_algorithm():
    """Executes sorting/searching and returns JSON execution trace."""
    action = request.form.get('action') # 'sort' or 'search'
    input_str = request.form.get('input_list', '')
    
    # Parse input list
    arr = [item.strip().upper() for item in input_str.split(",") if item.strip()]
    if not arr:
        return jsonify({'error': 'Input list cannot be empty!'})
        
    trace = []
    comparisons = 0
    swaps = 0
    elapsed_time = 0.0
    found_at = -1
    
    start_time = time.perf_counter()
    
    if action == 'sort':
        algo = request.form.get('sort_algo')
        # Copy input list for sorting
        sorted_arr = list(arr)
        n = len(sorted_arr)
        
        trace.append(f"Initial List: {list(sorted_arr)}")
        
        if algo == 'bubble':
            for i in range(n):
                swapped = False
                trace.append(f"--- Outer Pass {i+1} ---")
                for j in range(0, n-i-1):
                    comparisons += 1
                    val1, val2 = sorted_arr[j], sorted_arr[j+1]
                    if val1 > val2:
                        sorted_arr[j], sorted_arr[j+1] = sorted_arr[j+1], sorted_arr[j]
                        swaps += 1
                        swapped = True
                        trace.append(f"Comparison: '{val1}' > '{val2}'? YES. Swapped. Current list: {list(sorted_arr)}")
                    else:
                        trace.append(f"Comparison: '{val1}' > '{val2}'? NO. No swap.")
                if not swapped:
                    trace.append("No swaps occurred in this pass. Array is fully sorted. Breaking early.")
                    break
                    
        elif algo == 'selection':
            for i in range(n):
                min_idx = i
                trace.append(f"--- Pass {i+1} (Finding min from index {i}) ---")
                for j in range(i+1, n):
                    comparisons += 1
                    trace.append(f"Comparing current min '{sorted_arr[min_idx]}' with '{sorted_arr[j]}'")
                    if sorted_arr[j] < sorted_arr[min_idx]:
                        min_idx = j
                        trace.append(f"New minimum index found: {min_idx} (Value: '{sorted_arr[min_idx]}')")
                if min_idx != i:
                    sorted_arr[i], sorted_arr[min_idx] = sorted_arr[min_idx], sorted_arr[i]
                    swaps += 1
                    trace.append(f"Swapped index {i} ('{sorted_arr[min_idx]}') with minimum index {min_idx} ('{sorted_arr[i]}'). Current list: {list(sorted_arr)}")
                else:
                    trace.append(f"Index {i} ('{sorted_arr[i]}') was already the minimum. No swap.")
                    
        elapsed_time = (time.perf_counter() - start_time) * 1000 # convert to ms
        trace.append(f"Final Sorted List: {sorted_arr}")
        
        return jsonify({
            'success': True,
            'action': 'sort',
            'algo': algo.capitalize() + " Sort",
            'original_list': arr,
            'result_list': sorted_arr,
            'trace': trace,
            'comparisons': comparisons,
            'swaps': swaps,
            'time_ms': round(elapsed_time, 4)
        })
        
    elif action == 'search':
        algo = request.form.get('search_algo')
        target = request.form.get('target', '').strip().upper()
        
        if not target:
            return jsonify({'error': 'Search target key is required!'})
            
        if algo == 'linear':
            trace.append(f"Searching for target '{target}' using Linear Search...")
            for idx, item in enumerate(arr):
                comparisons += 1
                if item == target:
                    found_at = idx
                    trace.append(f"Index {idx}: Checked '{item}' == target '{target}'? MATCH FOUND!")
                    break
                else:
                    trace.append(f"Index {idx}: Checked '{item}' == target '{target}'? No match.")
            if found_at == -1:
                trace.append("Scanned entire list. Target not found.")
                
        elif algo == 'binary':
            # Binary search requires sorted array, let's sort it and trace that fact
            trace.append("Binary Search requires a sorted list. Pre-sorting list first...")
            sorted_arr = sorted(arr)
            trace.append(f"Sorted List: {sorted_arr}")
            trace.append(f"Searching for target '{target}' using Binary Search...")
            
            low = 0
            high = len(sorted_arr) - 1
            step = 1
            
            while low <= high:
                mid = (low + high) // 2
                mid_val = sorted_arr[mid]
                comparisons += 1
                
                trace.append(f"Step {step}: range=[{low}, {high}], mid={mid}, value at mid='{mid_val}'")
                
                if mid_val == target:
                    found_at = mid
                    trace.append(f"-> Checked mid value '{mid_val}' == target '{target}'? MATCH FOUND at sorted index {mid}!")
                    break
                elif mid_val < target:
                    low = mid + 1
                    trace.append(f"-> Checked mid value '{mid_val}' < target '{target}'? YES. Search right half: new low={low}")
                else:
                    high = mid - 1
                    trace.append(f"-> Checked mid value '{mid_val}' > target '{target}'? YES. Search left half: new high={high}")
                step += 1
                
            if found_at == -1:
                trace.append("Subdivision empty (low > high). Target not found.")
                
        elapsed_time = (time.perf_counter() - start_time) * 1000 # ms
        
        return jsonify({
            'success': True,
            'action': 'search',
            'algo': algo.capitalize() + " Search",
            'original_list': arr,
            'target': target,
            'found_at': found_at,
            'sorted_searched': (algo == 'binary'),
            'trace': trace,
            'comparisons': comparisons,
            'time_ms': round(elapsed_time, 4)
        })

    return jsonify({'error': 'Invalid Action Specified'})
