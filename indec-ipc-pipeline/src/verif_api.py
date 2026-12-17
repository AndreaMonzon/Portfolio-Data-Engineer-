from dotenv import load_dotenv
load_dotenv()

from src.client import IndecClient

client = IndecClient()
rows = client.fetch_ipc(periodo='gte.202610')
df = transform_ipc(rows)
print(df.columns.tolist())
print(df[df['rubro'] == 'IPC - Nacional'].head(3).to_string())