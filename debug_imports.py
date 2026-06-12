"""Debug script to test imports."""
import sys
try:
    print("Testing imports...")
    from app import db
    print("db OK")
    from app.models.user import User
    print("User OK")
    from app.models.property import Property  
    print("Property OK")
    from app.models.owner import Owner
    print("Owner OK")
    from app.models.sales import SalesTransaction
    print("SalesTransaction OK")
    from app.models.request import ResidentRequest
    print("ResidentRequest OK")
    from app.models.activity import ActivityLog
    print("ActivityLog OK")
    print("\nAll imports successful!")
except Exception as e:
    import traceback
    print(f"Error: {e}")
    traceback.print_exc()
    sys.exit(1)
