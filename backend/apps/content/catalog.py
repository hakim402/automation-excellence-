from django.db import models


class ServiceKey(models.TextChoices):
    WEB = "web", "Website & Web Services"
    SOFTWARE = "software", "Software Development"
    MOBILE = "mobile", "Mobile App Development"
    AI_AUTOMATION = "ai-automation", "AI & Automation"
    DIGITAL_MARKETING = "digital-marketing", "Digital Marketing & SEO"
    CYBERSECURITY = "cybersecurity", "Cybersecurity"
