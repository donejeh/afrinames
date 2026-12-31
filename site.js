'use strict';

const form = document.querySelector('#search');
const input = document.querySelector('#name');
const examples = document.querySelector('#examples');
const answer = document.querySelector('#answer');
const spellings = new Map();

// Case is immaterial for the lookup. Tone marks and dots are part of the spelling.
const key = value => value.trim().toLowerCase().normalize('NFC');

function checkName(event) {
  event.preventDefault();
  const query = key(input.value);
  answer.replaceChildren();
  if (!query) {
    answer.textContent = 'Enter a name to check.';
    return;
  }
  const name = spellings.get(query);
  if (name) {
    answer.textContent = name + ' is in this edition.';
    return;
  }
  const link = document.createElement('a');
  link.href = '#suggest';
  link.textContent = 'Suggest a name';
  answer.append('This spelling is missing from this edition. ', link);
}

function addExamples() {
  const preferred = ['Iremide', 'Ejeh', 'Kọ́lá', 'Temitope', 'Chinedu', 'Amina', 'Busayo'];
  const choices = new Set(preferred.map(n => spellings.get(key(n))).filter(Boolean));
  if (choices.size < 3) {
    for (const name of spellings.values()) {
      choices.add(name);
      if (choices.size === 3) break;
    }
  }
  examples.append('Try ');
  for (const name of [...choices].slice(0, 3)) {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = name;
    button.addEventListener('click', () => {
      input.value = name;
      form.requestSubmit();
    });
    examples.append(button);
  }
  examples.hidden = false;
}

async function loadDictionary() {
  try {
    const response = await fetch('./dictionaries/AfriNames-NG.json');
    if (!response.ok) throw new Error('Dictionary unavailable');
    const names = await response.json();
    if (!Array.isArray(names) || !names.length) throw new Error('No entries');
    for (const name of names) spellings.set(key(name), name);
    document.querySelector('#count').textContent =
      spellings.size.toLocaleString('en-NG') + (spellings.size === 1 ? ' spelling. ' : ' spellings. ');
    addExamples();
    form.querySelector('button').disabled = false;
  } catch {
    answer.textContent = location.protocol === 'file:'
      ? 'For search, open the site through a local web server. The files below are still available.'
      : 'Could not load the name list. Try refreshing the page or using the downloads below.';
  }
}

form.addEventListener('submit', checkName);
input.addEventListener('input', () => {
  if (spellings.size) answer.replaceChildren();
});
loadDictionary();
