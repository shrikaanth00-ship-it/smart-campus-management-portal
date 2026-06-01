from flask import Blueprint, render_template, request, flash
import os

directory_scan_bp = Blueprint('directory_scan', __name__, template_folder='../../templates')

# Custom User-Defined Exceptions
class DirectoryNotFoundError(Exception):
    """Raised when the requested folder path does not exist on disk."""
    pass

class EmptyDirectoryError(Exception):
    """Raised when the requested folder contains no files or folders."""
    pass

class RestrictedPathError(Exception):
    """Security Exception: Raised when path traversal escapes the project directory."""
    pass

# Helper to check paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

def build_tree(path, max_depth=3, current_depth=1):
    """Recursively builds a tree dictionary representing the directory structure."""
    tree = []
    try:
        for entry in os.scandir(path):
            # Ignore hidden files, __pycache__, .git, and .gemini folder
            if entry.name.startswith('.') or entry.name == '__pycache__' or entry.name == 'database.db':
                continue
                
            node = {'name': entry.name}
            if entry.is_dir():
                node['is_dir'] = True
                if current_depth < max_depth:
                    node['children'] = build_tree(entry.path, max_depth, current_depth + 1)
                else:
                    node['children'] = []
            else:
                node['is_dir'] = False
                try:
                    node['size'] = entry.stat().st_size
                except Exception:
                    node['size'] = 0
            tree.append(node)
    except Exception as e:
        # If folder read fails (permissions, etc.) return an error placeholder
        tree.append({'name': f"[Error reading folder: {str(e)}]", 'is_dir': False})
    
    # Sort: folders first, then files
    tree.sort(key=lambda x: (not x.get('is_dir', False), x['name'].lower()))
    return tree

@directory_scan_bp.route('/directory-scan', methods=['GET'])
def scan_page():
    """Renders the Directory Scanning visual page."""
    return render_template('directory_scan.html', scan_results=None, path_scanned=None)

@directory_scan_bp.route('/directory-scan/scan', methods=['POST'])
def scan_directory():
    """Validates user-submitted folder paths and outputs directory structures."""
    user_path = request.form.get('target_path', '').strip()
    
    scan_results = None
    path_scanned = None
    
    try:
        # 1. Resolve Path relative to workspace or absolute
        if not user_path or user_path == '.' or user_path == './':
            target_abs = PROJECT_ROOT
            user_path = "[Project Root]"
        else:
            # If path is not absolute, treat it as relative to the project root
            if not os.path.isabs(user_path):
                target_abs = os.path.abspath(os.path.join(PROJECT_ROOT, user_path))
            else:
                target_abs = os.path.abspath(user_path)
        
        path_scanned = target_abs
        
        # 2. Guardrails: Check if directory exists
        if not os.path.exists(target_abs):
            raise DirectoryNotFoundError(f"The path '{target_abs}' could not be located on this machine.")
            
        if not os.path.isdir(target_abs):
            raise DirectoryNotFoundError(f"The path '{target_abs}' is a file, not a directory.")
            
        # 3. Security Guardrails: Prevent scanning outside the workspace directory
        # Using commonpath checks if PROJECT_ROOT is a parent of target_abs
        try:
            common_path = os.path.commonpath([PROJECT_ROOT, target_abs])
            if common_path != PROJECT_ROOT:
                raise RestrictedPathError("Access Denied! Directory scanning is restricted to files inside the project workspace directory.")
        except ValueError:
            # Raised if on different drives on Windows, etc.
            raise RestrictedPathError("Access Denied! Cannot access paths located on separate drives.")
            
        # 4. Check if directory is empty
        # We also count non-hidden and non-system entries
        entries = [e for e in os.listdir(target_abs) if not e.startswith('.') and e != '__pycache__']
        if not entries:
            raise EmptyDirectoryError(f"The directory '{target_abs}' exists but contains no user files.")
            
        # 5. Build directory tree
        scan_results = build_tree(target_abs)
        flash(f"Directory scan of '{user_path}' completed successfully!", "success")
        
    except DirectoryNotFoundError as e:
        flash(f"DirectoryNotFoundError: {str(e)}", "error")
    except RestrictedPathError as e:
        flash(f"Security Warning [RestrictedPathError]: {str(e)}", "error")
    except EmptyDirectoryError as e:
        flash(f"EmptyDirectoryError: {str(e)}", "error")
    except Exception as e:
        flash(f"System Exception: An unexpected error occurred. Details: {str(e)}", "error")
        
    return render_template(
        'directory_scan.html',
        scan_results=scan_results,
        path_scanned=path_scanned,
        user_path_input=user_path
    )
