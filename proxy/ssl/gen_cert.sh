#!/bin/bash

# !!! KEYSIZE should be 4096 for deployment !!!
# But for testing, you can set it to 2048 because large keys take a long time to generate
KEYSIZE=4096

openssl req -nodes -x509 -newkey rsa:$KEYSIZE -keyout auto-scheduler-selfsigned.key -out auto-scheduler-selfsigned.crt -days 365 -subj "/C=ZA/ST=Western Provice/L=Cape Town/O=NRF/OU=SARAO/CN=localhost"

openssl dhparam -out dhparam.pem $KEYSIZE

openssl x509 -in auto-scheduler-selfsigned.crt -text -noout