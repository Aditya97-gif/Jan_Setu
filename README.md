# Jan_Setu

Jan Setu (जन सेतु) is a web app for citizens in India. It helps you understand government schemes, report problems in your neighbourhood, practise filling out applications, and check claims or images before sharing them.

**This version runs as a local demo.** Reports are saved in your local database. Applications, payments, and complaints do not go to government offices. Policy explanations and verification results use sample data, so check official sources before acting on them.

## Get started

If the app is running on your computer, open [Jan Setu](http://localhost:3000) and select **Explore services**. You can try all four tools without an account.

- Use the globe menu to choose English, Hindi, Bengali, Tamil, Telugu, or Marathi. Your choice is saved for the homepage and PolicyLens. Some forms remain in English.
- To create a local account, select **Sign in** and then **Create an account**. Use a test email and a password you do not use elsewhere.

## How to use Jan Setu

### Understand a scheme with [PolicyLens](http://localhost:3000/policylens)

1. Choose a language and paste a policy notice or upload a PDF, image, or text file. A link alone is saved as a reference.
2. Select **Analyse Document** to see the sample scholarship summary, benefits, and required documents.
3. Enter sample details and select **Check Eligibility**, or type a question and select **Ask**.

### Report a local issue with [FixMyCity](http://localhost:3000/report)

1. Choose a category, such as **Pothole** or **Streetlight**. Describe the problem and optionally attach a JPG or PNG photo up to 10 MB.
2. Enter the latitude and longitude, or select **Use My Location** if you are at the site and want to share its coordinates.
3. Select **Submit report**, then open **Track ticket** to see the status. You can find the ticket again on the [public dashboard](http://localhost:3000/dashboard).

The dashboard shows report locations, and anyone with access to the app can open ticket descriptions. Keep personal details out of reports. For practice, use a fictional location and description.

### Practise an application with [ServiceBot](http://localhost:3000/services)

1. Choose a scholarship, driving licence renewal, or farm subsidy.
2. Fill in the form with **fictional details only**. Never enter real Aadhaar or bank account numbers.
3. Read the consent statement, tick the box, and select **Start ServiceBot**.
4. Review the details. Select **Confirm demo** for a simulated reference number, or **Cancel** to stop.

### Check information with [TruthShield](http://localhost:3000/verify)

- For a message or headline, select **Text or claim**, paste the text, and select **Verify Claim**.
- For a photo, select **Image**, upload a JPG or PNG file, and select **Analyse Media**.

Read the evidence and limitations alongside the result. The demo cannot establish whether a claim is true or an image is authentic.

## Run the app on your computer

Install Docker with Docker Compose, Make, Python 3, and curl. Start Docker, open a terminal in the project folder, and run the following command.

```sh
make dev
```

The first run creates a local `.env` from `.env.example` if needed and builds the services. The default demo works without API keys. Once startup finishes, open [http://localhost:3000](http://localhost:3000).

| Task | Command or link |
| --- | --- |
| Check the API and supporting services | [Health check](http://localhost:8000/health) |
| View startup logs | `make logs` |
| Run automated tests with temporary data | `make test` |
| Stop the app and keep saved data | `make down` |
| Start the app again | `make dev` |
