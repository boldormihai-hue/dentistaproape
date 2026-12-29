import os
import sys

# Local configuration check only; never print credentials or call paid APIs.
if not os.environ.get('GOOGLE_PLACES_API_KEY'):
    print('GOOGLE_PLACES_API_KEY missing')
    sys.exit(1)
print('API key configured; no external request made.')
