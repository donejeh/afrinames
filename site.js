'use strict';

const form = document.querySelector('#search');
const input = document.querySelector('#name');
const examples = document.querySelector('#examples');
const answer = document.querySelector('#answer');
const spellings = new Map();
const related = new Map();

// Case is immaterial for the lookup. Tone marks and dots are part of the spelling.
const key = value => value.trim().toLowerCase().normalize('NFC');
// Use the broader key for suggestions only. Word receives the actual spelling.
const baseLetters = value => value.normalize('NFKD').replace(/[ʻʼ]|\P{L}/gu, '');

// Fetch the entire register on demand. The request never contains the query.
let register;
async function sourcesFor(name) {
  if (!register) {
    const response = await fetch('./data/ng/verified.csv');
    if (!response.ok) throw new Error('Register unavailable');
    const rows = (await response.text()).split(/\r?\n/);
    register = new Map(rows.slice(1).filter(Boolean).map(line => [line.slice(0, line.indexOf(',')), line]));
  }
  const line = register.get(name);
  if (!line) throw new Error('Register out of date');
  // Only the two URLs may be quoted. They can contain commas.
  const fields = line.match(/^(?:[^,]+,){2}("(?:[^"]|"")*"|[^,"]+),[^,]+,("(?:[^"]|"")*"|[^,"]+),/);
  if (!fields) throw new Error('Invalid evidence row');
  return fields.slice(1).map(value => {
    const url = new URL(value.replace(/^"|"$/g, '').replace(/""/g, '"'));
    if (url.protocol !== 'https:') throw new Error('Invalid source');
    const link = document.createElement('a');
    link.href = url.href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    const labels = {
      'www.wikidata.org': 'Wikidata',
      'pubmed.ncbi.nlm.nih.gov': 'PubMed',
      'doi.org': 'Journal article',
      'www.inecnigeria.org': 'INEC',
      'inecnigeria.org': 'INEC',
      'www.nuc.edu.ng': 'NUC',
      'api.datacite.org': 'DataCite',
      'www.ajol.info': 'African Journals Online',
      'openalex.org': 'OpenAlex',
      'doaj.org': 'DOAJ',
      'orcid.org': 'ORCID',
      'www.idref.fr': 'IdRef',
      'nigeriareposit.nln.gov.ng': 'National Library of Nigeria',
      'd-nb.info': 'German National Library',
      'data.bnf.fr': 'BnF',
      'www.ons.gov.uk': 'ONS',
      'www2.census.gov': 'US Census Bureau',
      'www150.statcan.gc.ca': 'Statistics Canada',
      'static.data.gouv.fr': 'data.gouv.fr',
      'www.insee.fr': 'Insee',
      'huggingface.co': 'US baby names'
    };
    const ext = url.hostname === 'nigeriareposit.nln.gov.ng' ? ['', 'PDF'] :
      (url.pathname + url.search).match(/\.(pdf|xlsx|zip|csv)$/i);
    const label = labels[url.hostname] || url.hostname.replace(/^www\./, '');
    const location = url.hash.slice(1).replace(/^page=/, 'p. ').replace(/^(?:.*:)?row=/, 'row ');
    const suffix = ext ? ' (' + ext[1].toUpperCase() + (location ? ', ' + location : '') + ')' : '';
    link.textContent = label + suffix;
    return link;
  });
}

function evidenceButton(name) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = 'View sources';
  button.addEventListener('click', async () => {
    button.textContent = 'Loading sources…';
    button.disabled = true;
    try {
      const [first, second] = await sourcesFor(name);
      // If the user has searched again, this button is already detached.
      button.replaceWith(first, ' · ', second);
    } catch {
      const link = document.createElement('a');
      link.href = './data/ng/verified.csv';
      link.textContent = 'Download sources (CSV)';
      button.replaceWith(link);
    }
  });
  return button;
}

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
    answer.append(name + ' is in this edition. ', evidenceButton(name));
    return;
  }
  const link = document.createElement('a');
  link.href = '#suggest';
  link.textContent = 'Suggest a name';
  const similar = /^[\p{L}\p{M}’'ʻʼ -]+$/u.test(query) && related.get(baseLetters(query));
  const message = similar
    ? 'This edition includes ' + similar + '. Your exact spelling is missing. '
    : 'This spelling is missing from this edition. ';
  answer.append(message, link);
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
    for (const name of names) {
      spellings.set(key(name), name);
      related.set(baseLetters(key(name)), name);
    }
    document.querySelector('#count').textContent =
      spellings.size.toLocaleString('en-NG') + (spellings.size === 1 ? ' verified spelling. ' : ' verified spellings. ');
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
