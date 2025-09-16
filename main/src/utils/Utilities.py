import pandas as pd

class Utilities:
    def __init__(self):
        pass

    @staticmethod
    def flatten_nested_dict(d, parent_key='', sep='_'):
        """Recursively flatten nested dictionaries"""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(Utilities.flatten_nested_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Convert list to string representation
                items.append((new_key, str(v)))
            else:
                items.append((new_key, v))
        return dict(items)

    @staticmethod
    def convert_to_csv(data):
        """Convert JSON data to CSV format"""
        if not data:
            return None
        
        # Ensure data is a list
        if isinstance(data, dict):
            data = [data]
        elif not isinstance(data, list):
            return None
        
        # If empty list
        if len(data) == 0:
            return None
        
        try:
            # Flatten nested objects for CSV
            flattened_data = []
            for item in data:
                if isinstance(item, dict):
                    flattened_item = Utilities.flatten_nested_dict(item)
                    flattened_data.append(flattened_item)
                else:
                    # Skip non-dict items
                    print(f"Skipping non-dict item: {type(item)}")
                    continue
            
            if not flattened_data:
                return None
            
            # Create DataFrame
            df = pd.DataFrame(flattened_data)
            
            # Handle datetime columns
            for col in df.columns:
                if 'timestamp' in col.lower() or 'time' in col.lower():
                    try:
                        df[col] = pd.to_datetime(df[col], errors='ignore')
                    except:
                        pass
            
            return df.to_csv(index=False)
        
        except Exception as e:
            print(f"Error converting to CSV: {e}")
            return None