# 🚀 WhatsApp Chatbot Integration Project

This project implements a Django-based WhatsApp chatbot using Celery for asynchronous processing and Docker Compose for easy environment setup.

---

## ⚙️ Setup and Installation

### Prerequisites

Ensure you have the following installed on your system:

- **Docker & Docker Compose:** Essential for running the application services.
- **`cloudflared` CLI:** Required for exposing your local development server to the public internet for WhatsApp webhooks. **(Install if you do not have it first!)**
- **Postman:** Recommended for testing the API endpoints.

### Running the Project Locally

Follow these steps to get the application environment running:

1.  **Build and Start Services:**
    This command builds the necessary Docker images and starts all defined services (Django web, Celery worker, Redis, and PostgreSQL).

    ```bash
    docker-compose up --build
    ```

2.  **Verify Container Status:**
    Confirm that all project containers are running.

    ```bash
    docker ps
    ```

3.  **Run Initial Database Migrations:**
    Database setup must be run inside the main application container.

    a. **Access the Web Container:**
    Replace `container_web` with the actual service name (e.g., `app-web-1` or the name defined in your `docker-compose.yml`).

    ```bash
    docker-compose exec -it container_web bash
    ```

    b. **Execute Migrations:**
    Once inside the container shell, apply the migrations:

    ```bash
    python manage.py migrate
    ```

---

## ✅ Running Tests

You can run all unit tests in the project using the Django test runner inside the web container.

1.  **Access the Web Container:**
    If you are not already in the container shell, run:

    ```bash
    docker-compose exec -it container_web bash
    ```

2.  **Execute All Tests:**
    Run the following command to discover and run all tests across all installed apps:

    ```bash
    python manage.py test
    ```

    _If you encounter "Ran 0 tests", try specifying an app name, e.g., `python manage.py test message`._

3.  **Exit the Container:**
    ```bash
    exit
    ```

---

## 🧪 How to Use and Test the Chatbot

The functionality requires setting up webhooks with your WhatsApp Business Solution Provider (e.g., D360) and then initiating the chat flow.

### You can use this postman collection:

https://yanti-9679665.postman.co/workspace/My-Workspace~251da047-0aeb-4a3d-8081-5e30de9dcfff/collection/46133092-97027afd-313d-49d8-855a-58c957f1e4cc?action=share&creator=46133092&active-environment=46133092-2fc5cbc5-b657-4b67-833c-f0f80edc0231

### 1. Configure the Webhook Endpoint

The WhatsApp provider needs a public URL to send incoming messages to.

1.  **Open a New Terminal Window.**
2.  **Start the Cloudflare Tunnel:**
    ```bash
    cloudflared tunnel --url http://localhost:8000
    ```
    _Keep this terminal open._ This command will output a unique, temporary public URL (e.g., `https://random-word.trycloudflare.com`). **Copy this URL.**

### 2. Register the Webhook with Your Provider (Postman)

You must configure your WhatsApp provider to send messages to your public URL.

1.  **Open Postman.**
2.  **Create a `POST` request** targeting your WhatsApp provider's webhook registration endpoint.
3.  **Set Headers:**
    - **Key:** `D360-API-KEY`
    - **Value:** `[Your API Key]`
4.  **Set Body (Raw/JSON):**
    ```json
    {
      "url": "your_cloudflare_link/whatsapp/webhook/"
    }
    ```
    _Replace `your_cloudflare_link` with the public URL you copied in Step 1._

### 3. Create a User and Initiate the Chat

You need to register the user's phone number in your Django database to trigger the welcome sequence.

1.  **Open Postman (Again).**
2.  **Create a `POST` request** to your user registration endpoint (e.g., `http://localhost:8000/api/auth/register/`).
3.  **Input Phone Number:** Use the phone number linked to your WhatsApp testing account.

    - **Body (Raw/JSON):**
      ```json
      {
        "username": "tester",
        "phone_number": "551146733492",
        "password": "yourpassword"
      }
      ```

    ```
      _Replace `551146733492` with the actual phone number you will be testing with._

    ```

4.  **Response:** A successful `201 Created` response means the user is saved, and the `send_text_message_task` is triggered.
5.  **Check WhatsApp:** You will immediately receive the welcome message in your WhatsApp app.

### 4. Test the Chat Flow

You can now interact with the chatbot:

| User Reply     | Expected Action                                                             |
| :------------- | :-------------------------------------------------------------------------- |
| `1`            | Receives **Company Details**                                                |
| `2`            | Receives **Product Information**                                            |
| `3`            | Receives **End Chat** confirmation and the conversation is marked inactive. |
| Any other text | Receives the **'Sorry, I didn't understand'** menu prompt.                  |
