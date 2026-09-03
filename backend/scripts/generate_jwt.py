from datetime import timedelta
import os
import sys
sys.path.append(os.getcwd())
from app.core.security import create_access_token

token = create_access_token({"sub": "admin_user_123"}, expires_delta=timedelta(days=3650))
print(token)
