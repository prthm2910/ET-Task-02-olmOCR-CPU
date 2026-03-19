import re

def repair_markdown_table(text):
    """
    Identifies broken Markdown tables (mismatched column counts) and repairs them 
    by padding headers or rows to the maximum column count found in the table.
    """
    lines = text.split('\n')
    new_lines = []
    
    i = 0
    while i < len(lines):
        # Identify start of a table
        if re.match(r'^\s*\|.*\|', lines[i]):
            table_lines = []
            while i < len(lines) and re.match(r'^\s*\|.*\|', lines[i]):
                table_lines.append(lines[i])
                i += 1
            
            if len(table_lines) >= 2: # At least header and divider/data
                # Parse columns
                parsed_rows = []
                max_cols = 0
                for tl in table_lines:
                    # Split and filter out empty strings from the ends
                    cols = [c.strip() for c in tl.strip().split('|')]
                    # If line starts/ends with |, first and last items will be empty
                    if tl.strip().startswith('|'): cols = cols[1:]
                    if tl.strip().endswith('|'): cols = cols[:-1]
                    parsed_rows.append(cols)
                    max_cols = max(max_cols, len(cols))
                
                # Repair the rows
                repaired_table = []
                for idx, row in enumerate(parsed_rows):
                    # Pad the row
                    padded_row = row + [""] * (max_cols - len(row))
                    
                    # Special case for the divider row (typically index 1)
                    if idx == 1 and all(re.match(r'^-+$', c) for c in row if c):
                         # Ensure the padded cells are also dividers
                         padded_row = [c if c else "---" for c in padded_row]
                    
                    repaired_table.append(f"| {' | '.join(padded_row)} |")
                
                new_lines.extend(repaired_table)
            else:
                new_lines.extend(table_lines)
        else:
            new_lines.append(lines[i])
            i += 1
            
    return '\n'.join(new_lines)
