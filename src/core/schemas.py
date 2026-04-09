from pydantic import BaseModel, Field
from typing import Optional

class PhotoFormSchema(BaseModel):
    photo_id: Optional[str] = Field(None, description="PHOTO ID #")
    contributor_name: Optional[str] = Field(None, description="CONTRIBUTOR NAME")
    photo_title: Optional[str] = Field(None, description="Give this photo a TITLE")
    
    where_neighborhood: Optional[str] = Field(None, description="Neighborhood")
    where_town_city: Optional[str] = Field(None, description="Town/City")
    where_state: Optional[str] = Field(None, description="State")
    where_country: Optional[str] = Field(None, description="Country")
    where_dont_know: bool = Field(False, description="I don't know where this was taken")
    
    when_year: Optional[str] = Field(None, description="Year")
    when_month: Optional[str] = Field(None, description="Month")
    when_day: Optional[str] = Field(None, description="Day")
    when_dont_know: bool = Field(False, description="I don't know when this was taken")
    
    people_1: Optional[str] = Field(None, description="Person 1 name")
    people_2: Optional[str] = Field(None, description="Person 2 name")
    people_3: Optional[str] = Field(None, description="Person 3 name")
    people_4: Optional[str] = Field(None, description="Person 4 name")
    people_dont_know: bool = Field(False, description="I don't know the people")
    
    describe_photo: Optional[str] = Field(None, description="Please DESCRIBE this photo")
    learn_more: Optional[str] = Field(None, description="Is there anything else to learn from this photo?")
    
    reviewer_1_initials: Optional[str] = Field(None, description="Reviewer #1 Initials")
    reviewer_2_initials: Optional[str] = Field(None, description="Reviewer #2 Initials")
    event_number: Optional[str] = Field(None, description="Event #")


class HealthFormSchema(BaseModel):
    date: Optional[str] = Field(None, description="Date on the form")
    patient_name: Optional[str] = Field(None, description="Patient Name")
    dob: Optional[str] = Field(None, description="Date of Birth (DOB)")
    address: Optional[str] = Field(None, description="Address")
    city: Optional[str] = Field(None, description="City")
    state: Optional[str] = Field(None, description="State")
    zip_code: Optional[str] = Field(None, description="Zip Code")
    gender: Optional[str] = Field(None, description="Gender")
    email: Optional[str] = Field(None, description="Email Address")
    phone: Optional[str] = Field(None, description="Phone #")
    marital_status: Optional[str] = Field(None, description="Marital Status")
    occupation: Optional[str] = Field(None, description="Occupation")
    referred_by: Optional[str] = Field(None, description="Referred By")
    
    emergency_contact_name: Optional[str] = Field(None, description="Emergency Contact Name")
    emergency_contact_phone: Optional[str] = Field(None, description="Emergency Contact Phone")
    
    medical_concerns: Optional[str] = Field(None, description="Describe your medical concerns (symptoms, diagnoses, etc)")
    current_medications: Optional[str] = Field(None, description="Are you currently taking any medication? (If yes, please describe)")


class GeneralExtractionSchema(BaseModel):
    markdown_content: str = Field(..., description="Extract the entire contents of the document accurately as Markdown. Preserve lists, tables, and paragraphs. Do not summarize.")
