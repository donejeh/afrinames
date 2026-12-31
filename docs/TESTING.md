# Test the Nigerian dictionary

The preview has passed file checks. Testing it inside Word on Windows, Word on Mac and LibreOffice Writer is still open. A search result in the browser only confirms that a spelling is in the file.

## Try it in a document

1. Start a blank document with spelling checks enabled. Pick an installed English proofing language and keep it the same for both runs. Turn off automatic language detection for this test if it changes the language.
2. Paste the paragraph below as plain text. Record which words the spelling checker flags before you install AfriNames. Ignore grammar and style suggestions.
3. [Enable the appropriate dictionary](../README.md#installation). Reopen the app and run the spelling checker again with the same text and settings.
4. Try entries from the beginning, middle and end of the [full list](../dictionaries/AfriNames-NG.txt). This helps detect partial imports. Also try the hyphen in Ene-Obong, the apostrophe in Mu'azu and the marks in Kọ́lá.
5. Disable only AfriNames and repeat. Leave your personal dictionary and proofing settings as you found them.

> Iremide met Onifade and Temitope. Busayo called Akinlowo and Omokayode. Ejeh invited Enalegwu and Inalegwu. Kọ́lá read the letter twice. The wrdzzq was unclear.

The deliberate typo **wrdzzq** should still be flagged. A word recognised before installation tells us nothing about the effect of AfriNames. If a name stays underlined, check the language setting, the dictionary checkbox and whether the app splits the word at punctuation.

## Report what happened

[Open a test report](https://github.com/donejeh/afrinames/issues/new?template=testing.yml). Include the application and version, operating system, proofing language, file version, names flagged before and after, and whether the typo was caught. Please leave out personal documents and account details.
