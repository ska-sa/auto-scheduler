const fs = require('fs');
const path = require('path');

const host = process.env.API_HOST || 'localhost';
const port = process.env.API_PORT || '8000';

const content = `export const environment = {
    host: "${host}",
    port: ${port}
};
`;

fs.writeFileSync(
  path.join(__dirname, 'src/environments/environment.ts'),
  content
);
