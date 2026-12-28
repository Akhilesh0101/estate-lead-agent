# Conversation evaluation

## A · New-build with FAQ

```text
Assistant > How may I help you?
Visitor > Buy
Assistant > Can I get your name?
Visitor > Ava
Assistant > Thanks, Ava.
Do you have a specific property in mind?
Visitor > No
Assistant > Are you looking for a new-build or a resale home?
Visitor > New-build
Assistant > What is your budget?
Visitor > When does Chelsea open?
Assistant > Our demo Chelsea branch opens Monday to Saturday from 10 am to 4 pm.
What is your budget?
Visitor > 1.5m
Assistant > What is the postcode of your location of interest?
Visitor > SW3 3RB
Assistant > Available homes
Willow Court Flat 1 · Flat · 2 bedrooms · £1,250,000
Can I get your phone number?
Visitor > [redacted]
Assistant > Can I get your email address?
Visitor > [redacted]
Assistant > Someone will get in touch within 24 hours via phone or email. Is there anything else I can help you with?
Visitor > No
Assistant > Thank you for chatting with us. Goodbye.
```
 PASS

## B · Resale

```text
Assistant > How may I help you?
Visitor > Buy
Assistant > Can I get your name?
Visitor > Ben
Assistant > Thanks, Ben.
Do you have a specific property in mind?
Visitor > No
Assistant > Are you looking for a new-build or a resale home?
Visitor > Resale
Assistant > What is your budget?
Visitor > 950k
Assistant > What is the postcode of your location of interest?
Visitor > SW3 5WU
Assistant > Available homes
Laurel Cottage · House · 4 bedrooms · £1,800,000
Can I get your phone number?
Visitor > [redacted]
Assistant > Can I get your email address?
Visitor > [redacted]
Assistant > Someone will get in touch within 24 hours via phone or email. Is there anything else I can help you with?
Visitor > No
Assistant > Thank you for chatting with us. Goodbye.
```
 PASS

## C · Named listing

```text
Assistant > How may I help you?
Visitor > Willow Court Flat 1
Assistant > Can I get your name?
Visitor > Maya
Assistant > Willow Court Flat 1 · Flat · 2 bedrooms · £1,250,000
Willow Court Flat 1, 11 Demo Lane, SW3 3RB · 2 bathrooms · available. A fictional home with a south-facing courtyard.
Can I get your phone number?
Visitor > [redacted]
Assistant > Can I get your email address?
Visitor > [redacted]
Assistant > Someone will get in touch within 24 hours via phone or email. Is there anything else I can help you with?
Visitor > No
Assistant > Thank you for chatting with us. Goodbye.
```
 PASS

## D · Seller

```text
Assistant > How may I help you?
Visitor > Sell
Assistant > Can I get your name?
Visitor > Ravi
Assistant > Thanks, Ravi.
What is your postcode?
Visitor > GU1 3AD
Assistant > Can I get your phone number?
Visitor > [redacted]
Assistant > Can I get your email address?
Visitor > [redacted]
Assistant > Someone will get in touch within 24 hours via phone or email. Is there anything else I can help you with?
Visitor > No
Assistant > Thank you for chatting with us. Goodbye.
```
 PASS

## Below minimum

```text
Assistant > How may I help you?
Visitor > Buy
Assistant > Can I get your name?
Visitor > Jo
Assistant > Thanks, Jo.
Do you have a specific property in mind?
Visitor > No
Assistant > Are you looking for a new-build or a resale home?
Visitor > New-build
Assistant > What is your budget?
Visitor > 950k
Assistant > Sorry, we don't cater to new-build properties under £1 million. Please call 020 7946 0100.
Thank you for chatting with us. Goodbye.
```
 PASS

## Outside territory

```text
Assistant > How may I help you?
Visitor > Sell
Assistant > Can I get your name?
Visitor > Jo
Assistant > Thanks, Jo.
What is your postcode?
Visitor > AB1 2DE
Assistant > Sorry, we don't cater to the postcode you provided. Please call 020 7946 0100.
Thank you for chatting with us. Goodbye.
```
 PASS

## No affordable listing

```text
Assistant > How may I help you?
Visitor > New-build
Assistant > Can I get your name?
Visitor > Jo
Assistant > Thanks, Jo.
What is your budget?
Visitor > 1m
Assistant > What is the postcode of your location of interest?
Visitor > SW3 3RB
Assistant > Sorry, we have no available homes matching your requirements right now. Please call 020 7946 0100.
Thank you for chatting with us. Goodbye.
```
 PASS

7/7 passed (100%)
