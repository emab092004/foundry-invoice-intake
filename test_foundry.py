import os
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

# 1. Load variables from your .env file into os.environ
load_dotenv()

project_endpoint = os.environ["AZURE_AI_PROJECT_ENDPOINT"]
deployment_name = os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"]

# 2. Connect to Microsoft Foundry using your az login session
with DefaultAzureCredential() as credential:
    with AIProjectClient(endpoint=project_endpoint, credential=credential) as project_client:
        # 3. Get an authenticated OpenAI client wired to your Foundry project
        openai_client = project_client.get_openai_client()

        # 4. Send a quick test prompt to gpt-4.1-mini
        response = openai_client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": "You are a concise finance assistant."},
                {"role": "user", "content": "Reply with 'Foundry connection OK!' and today's focus: invoice automation."},
            ],
            max_tokens=50,
        )

        print("Model Reply:", response.choices[0].message.content)
        print("Tokens Used:", response.usage.total_tokens)