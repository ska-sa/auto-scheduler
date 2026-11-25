const fs = require('fs');
const path = require('path');

const API_BASE_URL = process.env.API_BASE_URL || 'https://localhost/api/v1';

const content = `export const environment = {
    production: true,
    apiBaseURL: "${API_BASE_URL}",
  };
`;

fs.writeFileSync(
  path.join(__dirname, 'src/environments/environment.ts'),
  content
);
