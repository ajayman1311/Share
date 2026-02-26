# Use an official lightweight Python image
FROM python:3.11-slim

# Set the working directory inside the container
WORKDIR /app

# Copy the requirements file first to leverage Docker cache
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY Share.py .

# Create the folder for storage (though the script does this, 
# it's good practice to define it here)
RUN mkdir -p vault_files

# Expose the port the app runs on
EXPOSE 5000

# Run the application
CMD ["python", "Share.py"]