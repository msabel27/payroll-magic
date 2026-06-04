/**
 * Payroll Magic - Google Apps Script web app.
 * Serves the converter page. All parsing/generation happens in the browser
 * (see Index.html), so the payroll file is never uploaded to Google.
 */
function doGet() {
  return HtmlService.createHtmlOutputFromFile('Index')
    .setTitle('Payroll Magic')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}
