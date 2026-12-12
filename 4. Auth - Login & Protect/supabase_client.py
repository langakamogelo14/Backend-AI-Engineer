import os
from dotenv import load_dotenv
from supabase import create_client, ClientOptions

load_dotenv()

URL = os.environ["SUPABASE_URL"]
KEY = os.environ["SUPABASE_KEY"]


def new_client():
    options = ClientOptions(
        auto_refresh_token=False,
        persist_session=False
    )

    return create_client(URL, KEY, options)