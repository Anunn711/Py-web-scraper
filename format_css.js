/*
run this using npm install prettier
node format_css.js
*/

const fs = require('fs');
const path = require('path');
const prettier = require('prettier');

const cssDir = path.join(__dirname, 'css_files');

fs.readdir(cssDir, (err, files) => {
  if (err) {
    console.error('Error reading directory:', err);
    return;
  }

  files.forEach(file => {
    if (path.extname(file) === '.css') {
      const filePath = path.join(cssDir, file);
      
      fs.readFile(filePath, 'utf8', (err, data) => {
        if (err) {
          console.error(`Error reading ${file}:`, err);
          return;
        }

        prettier.resolveConfig('.prettierrc')
          .then(options => {
            return prettier.format(data, { 
              ...options, 
              parser: 'css' 
            });
          })
          .then(formatted => {
            fs.writeFile(filePath, formatted, err => {
              if (err) {
                console.error(`Error writing ${file}:`, err);
                return;
              }
              console.log(`Formatted ${file} successfully!`);
            });
          })
          .catch(error => {
            console.error(`Error formatting ${file}:`, error);
          });
      });
    }
  });
});