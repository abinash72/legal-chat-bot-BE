from setuptools import setup, find_packages

setup(
    name="legal-chatbot-backend",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "flask==2.3.3",
        "flask-cors==4.0.0",
        "psycopg2-binary==2.9.9",
        "python-dotenv==1.0.0",
        "PyJWT==2.8.0",
        "bcrypt==4.0.1",
        "requests==2.31.0",
        "python-dateutil==2.8.2"
    ],
    author="Your Name",
    author_email="your.email@example.com",
    description="Backend for Legal Chatbot application",
    keywords="legal chatbot flask postgresql",
    python_requires=">=3.8",
) 