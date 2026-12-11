// English UI text: the reference dictionary. hi.js and mr.js must have the same keys.
// Placeholders such as {name} are filled by t(key, { name }).
const en = {
  language: {
    label: 'App language',
    changed: 'Language changed to English',
    saveFailed: 'Could not save the language. Please try again.',
  },
  errors: {
    generic: 'Something went wrong. Please try again.',
    invalidLogin: 'Invalid email or password',
    tooManyAttempts: 'Too many attempts. Please wait a few minutes and try again.',
    emailExists: 'An account with this email already exists',
    phoneExists: 'An account with this phone number already exists',
    emailOrPhoneExists: 'An account with this email or phone number already exists',
    deactivated: 'Account is deactivated',
    loginFailed: 'Login failed. Please check your credentials.',
    registerFailed: 'Registration failed. Please try again.',
    languageSave: 'Could not save the language.',
    fetchFarms: 'Failed to fetch farms',
    createFarm: 'Failed to create farm',
    updateFarm: 'Failed to update farm',
  },
  common: {
    loading: 'Loading…',
    save: 'Save',
    cancel: 'Cancel',
    delete: 'Delete',
    submit: 'Submit',
    retry: 'Try again',
    close: 'Close',
    yes: 'Yes',
    no: 'No',
    acres: 'acres',
    notAvailable: 'Not available',
    translating: 'Translating…',
  },
};

export default en;
