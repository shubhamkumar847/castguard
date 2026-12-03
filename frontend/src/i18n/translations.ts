import type { AppScreen, ReliabilityState } from '../types/reliability';

export type LanguageCode = 'en' | 'bn' | 'hi' | 'ne';

export interface KishanStrings {
  modeButton: string;
  exitButton: string;
  headerBadge: string;
  title: string;
  subtitle: string;
  selectLabel: string;
  demoOptionSuffix: string;
  pastExampleLabel: string;
  checkButton: string;
  question: string;
  badges: Record<
    ReliabilityState,
    {
      label: string;
      summary: string;
      advice: string;
    }
  >;
  whyLabel: string;
  whySynthetic: string;
  whyPastExample: string;
  whyCustom: string;
  whyAreaOk: string;
  whyAreaAbstain: string;
  backendGroupLabel: string;
  areaGroupLabel: string;
  customCheckLabel: string;
  areaBadgeOk: string;
  areaSummaryOk: string;
  areaAdviceOk: string;
  whereLabel: string;
  whereValue: string;
  whenLabel: string;
  rainLabel: string;
  rainMissing: string;
  rainPastPrefix: string;
  rainPastVs: string;
  rainPastUnit: string;
  safetyTitle: string;
  safetyBody: string;
  switchBackHint: string;
}

export interface GlossaryEntry {
  term: string;
  plain: string;
  technical: string;
}

export interface LanguageStrings {
  code: LanguageCode;
  nativeLabel: string;
  isDraft: boolean;
  draftNotice: string;
  subtitle: string;
  modeSyntheticBadge: string;
  modeValidatedBadge: string;
  languageLabel: string;
  largeTextLabel: string;
  highContrastLabel: string;
  disclaimerStrip: string;
  nav: Record<AppScreen, string>;
  caseLabel: string;
  checkButton: string;
  checkingButton: string;
  loadingText: string;
  recordTitle: string;
  dashboardQuestion: string;
  pointVsBasinNote: string;
  locationLabel: string;
  issuedLabel: string;
  validWindowLabel: string;
  leadTimeLabel: string;
  hoursAheadSuffix: string;
  forecastValueLabel: string;
  sourceVersionLabel: string;
  observedValueLabel: string;
  signedErrorLabel: string;
  datasetModelVersionLabel: string;
  missingValueText: string;
  pastOnlyNote: string;
  pBustLabel: string;
  abstainReasonTitle: string;
  decisionReasons: {
    SYNTHETIC_DEMO_UNVALIDATED: string;
    NO_VALIDATED_MODEL: string;
    TRUST_VALIDATED: string;
    CAUTION_VALIDATED: string;
    ABSTAIN_BACKEND: string;
  };
  badges: Record<
    ReliabilityState,
    {
      symbol: string;
      shortTag: string;
      badgeLabel: string;
      srText: string;
      oneLineSummary: string;
      guidance: string;
    }
  >;
  backendReasonCodes: Record<string, string>;
  glossaryTitle: string;
  glossary: GlossaryEntry[];
  kishan: KishanStrings;
  errorTitle: string;
  errorHint: string;
  tryAgain: string;
  emptyCases: string;
  checkAgain: string;
}

export const TRANSLATIONS: Record<LanguageCode, LanguageStrings> = {
  en: {
    code: 'en',
    nativeLabel: 'English (en)',
    isDraft: false,
    draftNotice: '',
    subtitle: 'Rainfall forecast reliability checker (does not issue forecasts)',
    modeSyntheticBadge: 'SYNTHETIC DEMO · RESEARCH PROTOTYPE',
    modeValidatedBadge: 'VALIDATED MODEL · ADVISORY ONLY',
    languageLabel: 'Language',
    largeTextLabel: 'Aa+ Large Text',
    highContrastLabel: 'High Contrast',
    disclaimerStrip:
      'Complements, never replaces, IMD/CWC official warnings. Not a flood prediction. Low bust risk ≠ low flood risk.',
    nav: {
      dashboard: 'Dashboard',
      history: 'Case History',
      provenance: 'Provenance',
      methodology: 'Methodology & Scope',
      research: 'Dataset Status',
    },
    caseLabel: 'Choose a sample or verified check',
    checkButton: 'Re-check Reliability',
    checkingButton: 'Checking…',
    loadingText: 'Checking forecast reliability record…',
    recordTitle: 'Forecast Trust Check',
    dashboardQuestion: 'Can I rely on this rainfall forecast today?',
    pointVsBasinNote: 'Single 0.25° grid cell only — NOT a Teesta basin average.',
    locationLabel: 'Spatial support',
    issuedLabel: 'Issued time',
    validWindowLabel: 'Valid window',
    leadTimeLabel: 'Lead time',
    hoursAheadSuffix: 'h',
    forecastValueLabel: 'Forecast rainfall',
    sourceVersionLabel: 'Source & version',
    observedValueLabel: 'Observed rainfall (IMD)',
    signedErrorLabel: 'Signed error (fcst − obs)',
    datasetModelVersionLabel: 'Dataset / model ID',
    missingValueText: '— (not available / withheld)',
    pastOnlyNote: 'Observed & error are shown only for past verified cases.',
    pBustLabel: 'Calibrated P(BUST)',
    abstainReasonTitle: 'Why reliability is not issued:',
    decisionReasons: {
      SYNTHETIC_DEMO_UNVALIDATED:
        'Synthetic demonstration mode — reliability model not yet validated for operational forecasts (p_bust: null).',
      NO_VALIDATED_MODEL:
        'Reliability model not yet validated for this location/variable; no calibrated bust probability exists.',
      TRUST_VALIDATED: 'Within validated scope, no elevated error signal detected.',
      CAUTION_VALIDATED:
        'Elevated risk of large forecast error — verify with IMD observations before acting.',
      ABSTAIN_BACKEND:
        'Insufficient validated input data or outside supported model scope.',
    },
    badges: {
      TRUST: {
        symbol: '✓',
        shortTag: 'TRUST (Qualified)',
        badgeLabel: 'No elevated bust signal',
        srText: 'No elevated bust signal: within validated scope, no elevated error signal detected',
        oneLineSummary: 'Within validated scope, no elevated error signal detected.',
        guidance:
          'You may use the rainfall forecast alongside routine checks. Low bust risk still does not mean low flood risk.',
      },
      CAUTION: {
        symbol: '⚠',
        shortTag: 'CAUTION',
        badgeLabel: 'CAUTION',
        srText: 'Caution: elevated forecast error risk — verify with IMD observations before acting',
        oneLineSummary:
          'Elevated risk of large forecast error — verify with IMD observations before acting.',
        guidance:
          'Cross-check live IMD observations and official CWC/IMD advisories before operational gate/response steps.',
      },
      ABSTAIN: {
        symbol: '–',
        shortTag: 'ABSTAIN',
        badgeLabel: 'ABSTAIN — Not assessed',
        srText: 'Abstain: reliability not assessed',
        oneLineSummary:
          'Reliability not assessed — synthetic demo or insufficient validated data.',
        guidance:
          'Do not treat abstention as safe. Rely directly on official IMD and CWC hydrological bulletins.',
      },
    },
    backendReasonCodes: {
      NO_ELEVATED_SIGNAL: 'Synthetic fixture indicators fall within baseline demo bounds.',
      ELEVATED_DISAGREEMENT:
        'Synthetic replay fixture flagged elevated disagreement between synthetic inputs (not a validated forecast evaluation).',
      INPUT_INCOMPLETE: 'Required input features were incomplete at issue time.',
      OUT_OF_SUPPORTED_SCOPE: 'Case falls outside supported validation scope.',
    },
    glossaryTitle: 'Key terms (plain guide)',
    glossary: [
      {
        term: 'Bust',
        plain: 'A large mismatch between the forecasted rainfall and the rainfall measured later by IMD.',
        technical: 'Large categorical or absolute error |forecast_mm − observed_mm| above a future operational threshold (currently OPEN_UNSET in Gate 0).',
      },
      {
        term: 'Abstain',
        plain: 'CASTGUARD intentionally withholds a reliability rating rather than guessing.',
        technical: 'Triggered whenever p_bust is null, required features are missing, inputs are out of scope, or the runtime is in synthetic/unvalidated mode.',
      },
      {
        term: 'Lead time',
        plain: 'Hours between when the forecast was issued and the end of the checked rainfall period.',
        technical: 'For GEFSv12 c00 paired with IMD daily rain: 00:00 UTC initialization covering +3h to +27h (03:00 UTC day D to 03:00 UTC day D+1).',
      },
      {
        term: 'Accumulation window',
        plain: 'The exact 24-hour window the rain measurement covers (ends 08:30 IST).',
        technical: 'IMD daily grid date D represents 24h accumulated rainfall ending 03:00 UTC (08:30 IST) on date D, despite NetCDF metadata stamping 00:00Z.',
      },
    ],
    kishan: {
      modeButton: 'Kishan Mode',
      exitButton: 'Exit Kishan Mode',
      headerBadge: 'SIMPLE FARMER VIEW',
      title: 'Kishan Weather Trust Helper',
      subtitle: 'Simple guide to check if today’s rain forecast looks steady before farm work.',
      selectLabel: 'Choose a check',
      demoOptionSuffix: 'Demo Sample Check',
      pastExampleLabel: 'Past Rain Example (10 Jul 2019 — near Jalpaiguri)',
      checkButton: 'Check Now',
      question: 'Should I trust this weather forecast for my field today?',
      badges: {
        TRUST: {
          label: 'Forecast looks steady',
          summary: 'Weather signs match each other in this check.',
          advice: 'You can plan normal field work, and still listen to local IMD radio/TV updates.',
        },
        CAUTION: {
          label: 'Be extra careful before big farm work',
          summary: 'Weather signs do not fully agree, so actual rain may differ.',
          advice: 'Wait for the next update before spraying fertiliser, pesticide, or harvesting.',
        },
        ABSTAIN: {
          label: 'Cannot check reliably yet (Demo)',
          summary: 'This is only a sample check — do not use it to decide farm work.',
          advice: 'Check your local IMD / Block agriculture or Panchayat weather notice before spraying, irrigation, or harvesting.',
        },
      },
      whyLabel: 'Simple reason:',
      whySynthetic: 'Live local village trust scoring is not active yet — this screen is showing a practice sample.',
      whyPastExample: 'This is a real past rain comparison for checking records, not today’s live village check.',
      whyCustom: 'You entered custom forecast numbers; calibrated trust scoring is not active yet so use official IMD advisories.',
      whyAreaOk: 'Sub-basin research model v2.1 estimated likely rainfall difference (± mm), without calibrated flood/trust P(BUST).',
      whyAreaAbstain: 'Sub-basin model weights are not loaded locally, so CASTGUARD stays safe and abstains.',
      backendGroupLabel: 'Sample, Custom & Past Checks',
      areaGroupLabel: '25 River Sub-Basin Locations (Rain Guide)',
      customCheckLabel: 'Custom Rain Forecast Check (enter 5 values)',
      areaBadgeOk: 'Sub-basin rain difference guide ready',
      areaSummaryOk: 'Research estimate only — actual basin rainfall can vary within the uncertainty band shown below.',
      areaAdviceOk: 'Check your local IMD / Block agriculture or Panchayat notice before spraying, irrigation, or harvesting.',
      whereLabel: 'Place',
      whereValue: 'One small spot near Jalpaiguri (26.5°N, 88.75°E — not the whole river basin)',
      whenLabel: 'Time period (Local Time)',
      rainLabel: 'Rain details',
      rainMissing: 'Rain amount is not included in this practice sample.',
      rainPastPrefix: 'Forecast rain:',
      rainPastVs: '· Actual rain measured:',
      rainPastUnit: 'mm',
      safetyTitle: 'Important safety rule for farmers:',
      safetyBody: 'Always follow official IMD weather and flood bulletins and local Panchayat instructions.',
      switchBackHint: 'Want full technical tables & science data?',
    },
    errorTitle: 'Could not reach the backend reliability service.',
    errorHint:
      'Ensure the backend API is running on port 8000, or consult Historical Verified Records & IMD official bulletins directly.',
    tryAgain: 'Try Again',
    emptyCases: 'No replay cases were returned by the backend service.',
    checkAgain: 'Check Again',
  },

  bn: {
    code: 'bn',
    nativeLabel: 'বাংলা (Bengali — Draft)',
    isDraft: true,
    draftNotice:
      'Draft translation (বাংলা) — আঞ্চলিক ও প্রশাসনিক পরিভাষার চূড়ান্ত পর্যালোচনা বাকি। গুরুত্বপূর্ণ সিদ্ধান্তে ইংরেজি ও সরকারি IMD নির্দেশিকা মিলিয়ে নিন।',
    subtitle: 'বৃষ্টিপাত পূর্বাভাসের নির্ভরযোগ্যতা যাচাইকারী (পূর্বাভাস তৈরি করে না)',
    modeSyntheticBadge: 'সিন্থেটিক ডেমো · গবেষণা প্রোটোটাইপ',
    modeValidatedBadge: 'যাচাইকৃত মডেল · কেবল সহায়ক তথ্য',
    languageLabel: 'ভাষা / Language',
    largeTextLabel: 'Aa+ বড় লেখা',
    highContrastLabel: 'উচ্চ কনট্রাস্ট',
    disclaimerStrip:
      'IMD/CWC-র সরকারি সতর্কবার্তার পরিপূরক, কখনোই বিকল্প নয়। এটি বন্যার পূর্বাভাস নয়। কম ত্রুটি ঝুঁকি ≠ কম বন্যা ঝুঁকি।',
    nav: {
      dashboard: 'ড্যাশবোর্ড',
      history: 'পূর্ববর্তী নথি',
      provenance: 'উৎস ও প্রমাণ (Provenance)',
      methodology: 'পদ্ধতি ও সীমা',
      research: 'ডেটাসেট অবস্থা',
    },
    caseLabel: 'নমুনা বা যাচাইকৃত নথি বাছুন',
    checkButton: 'পুনরায় যাচাই করুন',
    checkingButton: 'যাচাই চলছে…',
    loadingText: 'পূর্বাভাসের নির্ভরযোগ্যতা যাচাই করা হচ্ছে…',
    recordTitle: 'পূর্বাভাস আস্থা যাচাই',
    dashboardQuestion: 'আজকের বৃষ্টিপাতের পূর্বাভাসের ওপর কি ভরসা করা যায়?',
    pointVsBasinNote: 'কেবল একটি 0.25° গ্রিড বিন্দু — তিস্তা অববাহিকার গড় নয়।',
    locationLabel: 'স্থানীয় পরিধি',
    issuedLabel: 'প্রকাশের সময়',
    validWindowLabel: 'কার্যকর সময়সীমা',
    leadTimeLabel: 'লিড টাইম',
    hoursAheadSuffix: 'ঘণ্টা',
    forecastValueLabel: 'পূর্বাভাসিত বৃষ্টিপাত',
    sourceVersionLabel: 'উৎস ও সংস্করণ',
    observedValueLabel: 'পরিমাপিত বৃষ্টিপাত (IMD)',
    signedErrorLabel: 'ত্রুটি (পূর্বাভাস − পরিমাপ)',
    datasetModelVersionLabel: 'ডেটাসেট / মডেল আইডি',
    missingValueText: '— (তথ্য অনুপস্থিত / স্থগিত)',
    pastOnlyNote: 'পরিমাপিত মান ও ত্রুটি কেবল অতীতের যাচাইকৃত ঘটনার জন্য দেখানো হয়।',
    pBustLabel: 'ক্যালিব্রেটেড P(BUST)',
    abstainReasonTitle: 'কেন নির্ভরযোগ্যতা রেটিং দেওয়া হয়নি:',
    decisionReasons: {
      SYNTHETIC_DEMO_UNVALIDATED:
        'সিন্থেটিক ডেমো মোড — কার্যকর পূর্বাভাসের জন্য নির্ভরযোগ্যতা মডেল এখনও যাচাইকৃত নয় (p_bust: null)।',
      NO_VALIDATED_MODEL:
        'এই স্থান বা চলকের জন্য যাচাইকৃত নির্ভরযোগ্যতা মডেল এখনও নেই।',
      TRUST_VALIDATED: 'যাচাইকৃত সীমার মধ্যে অতিরিক্ত ত্রুটির সংকেত পাওয়া যায়নি।',
      CAUTION_VALIDATED:
        'বড় পূর্বাভাস ত্রুটির ঝুঁকি বেশি — পদক্ষেপ নেওয়ার আগে IMD পর্যবেক্ষণের সাথে যাচাই করুন।',
      ABSTAIN_BACKEND:
        'পর্যাপ্ত যাচাইকৃত তথ্য নেই বা সমর্থিত সীমার বাইরে।',
    },
    badges: {
      TRUST: {
        symbol: '✓',
        shortTag: 'TRUST (সীমিত)',
        badgeLabel: 'অতিরিক্ত ত্রুটি সংকেত নেই',
        srText: 'অতিরিক্ত ত্রুটি সংকেত নেই: যাচাইকৃত সীমার মধ্যে স্বাভাবিক',
        oneLineSummary: 'যাচাইকৃত সীমার মধ্যে অতিরিক্ত ত্রুটির সংকেত পাওয়া যায়নি।',
        guidance:
          'নিয়মিত যাচাইয়ের সাথে পূর্বাভাস ব্যবহার করতে পারেন। মনে রাখবেন, কম পূর্বাভাস ত্রুটি মানেই কম বন্যা ঝুঁকি নয়।',
      },
      CAUTION: {
        symbol: '⚠',
        shortTag: 'সতর্কতা (CAUTION)',
        badgeLabel: 'সতর্কতা (CAUTION)',
        srText: 'সতর্কতা: বড় পূর্বাভাস ত্রুটির উচ্চ ঝুঁকি — IMD পর্যবেক্ষণের সাথে মিলিয়ে নিন',
        oneLineSummary:
          'বড় পূর্বাভাস ত্রুটির ঝুঁকি বেশি — সিদ্ধান্তের আগে IMD পর্যবেক্ষণের সাথে যাচাই করুন।',
        guidance:
          'যেকোনো মাঠ বা জলাধার সিদ্ধান্তের আগে সরকারি IMD পর্যবেক্ষণ ও CWC বুলেটিন মিলিয়ে নিন।',
      },
      ABSTAIN: {
        symbol: '–',
        shortTag: 'বিরত (ABSTAIN)',
        badgeLabel: 'ABSTAIN — মূল্যায়ন স্থগিত',
        srText: 'বিরত: নির্ভরযোগ্যতা মূল্যায়ন করা হয়নি',
        oneLineSummary:
          'নির্ভরযোগ্যতা মূল্যায়ন করা হয়নি — সিন্থেটিক ডেমো বা পর্যাপ্ত যাচাইকৃত তথ্য নেই।',
        guidance:
          'মূল্যায়ন স্থগিত থাকাকে নিরাপদ ভাববেন না। সরাসরি সরকারি IMD ও CWC বুলেটিন অনুসরণ করুন।',
      },
    },
    backendReasonCodes: {
      NO_ELEVATED_SIGNAL: 'সিন্থেটিক নমুনার সূচকগুলো স্বাভাবিক সীমার মধ্যে রয়েছে।',
      ELEVATED_DISAGREEMENT:
        'সিন্থেটিক রিপ্লে নমুনায় অভ্যন্তরীণ অমিল চিহ্নিত হয়েছে (বাস্তব মডেল মূল্যায়ন নয়)।',
      INPUT_INCOMPLETE: 'প্রকাশের সময় প্রয়োজনীয় তথ্য অসম্পূর্ণ ছিল।',
      OUT_OF_SUPPORTED_SCOPE: 'বর্তমান ক্ষেত্রটি সমর্থিত যাচাই সীমার বাইরে।',
    },
    glossaryTitle: 'মূল শব্দের সহজ ব্যাখ্যা',
    glossary: [
      {
        term: 'Bust (বড় ত্রুটি)',
        plain: 'পূর্বাভাসিত বৃষ্টিপাত ও পরে IMD-তে মাপা প্রকৃত বৃষ্টিপাতের মধ্যে বড় পার্থক্য।',
        technical: '|forecast_mm − observed_mm| ত্রুটি নির্ধারিত সীমা অতিক্রম করা (বর্তমানে সীমা অনির্ধারিত)।',
      },
      {
        term: 'Abstain (মূল্যায়ন বিরতি)',
        plain: 'অনুমান না করে CASTGUARD ইচ্ছাকৃতভাবে নির্ভরযোগ্যতা রেটিং দেওয়া থেকে বিরত থাকে।',
        technical: 'যখন p_bust = null, তথ্য অসম্পূর্ণ, সীমার বাইরে, বা সিন্থেটিক/অযাচাইকৃত মোড চালু থাকে।',
      },
      {
        term: 'Lead time (লিড টাইম)',
        plain: 'পূর্বাভাস প্রকাশ থেকে কার্যকর বৃষ্টিপাতের সময়সীমা শেষ হওয়া পর্যন্ত সময়ের ব্যবধান।',
        technical: 'GEFSv12 c00 (00:00 UTC) থেকে IMD দৈনিক সময়সীমা +3h থেকে +27h (03:00 UTC → পরদিন 03:00 UTC)।',
      },
      {
        term: 'Accumulation window (সঞ্চয় সময়সীমা)',
        plain: 'মোট ২৪ ঘণ্টার বৃষ্টি পরিমাপের নির্দিষ্ট সময়সীমা (সকাল ০৮:৩০ IST-তে শেষ হয়)।',
        technical: 'IMD দৈনিক গ্রিড তারিখ D বোঝায় ওই দিনের 03:00 UTC (08:30 IST)-তে শেষ হওয়া ২৪ ঘণ্টা।',
      },
    ],
    kishan: {
      modeButton: 'কিষাণ মোড',
      exitButton: 'সাধারণ ড্যাশবোর্ডে ফিরুন',
      headerBadge: 'সহজ কৃষক সংস্করণ',
      title: 'কৃষক আবহাওয়া আস্থা সহায়িকা',
      subtitle: 'মাঠের কাজের আগে আজকের বৃষ্টির পূর্বাভাস কতটা ভরসাযোগ্য তা দেখার সহজ উপায়।',
      selectLabel: 'কোনটি দেখতে চান বাছুন',
      demoOptionSuffix: 'অনুশীলন নমুনা',
      pastExampleLabel: 'আগের বৃষ্টির আসল উদাহরণ (১০ জুলাই ২০১৯ — জলপাইগুড়ি)',
      checkButton: 'এখনই যাচাই করুন',
      question: 'আজ মাঠের কাজের জন্য কি এই আবহাওয়ার পূর্বাভাসের ওপর ভরসা করা যায়?',
      badges: {
        TRUST: {
          label: 'পূর্বাভাস স্থিতিশীল মনে হচ্ছে',
          summary: 'এই যাচাইয়ে আবহাওয়ার সংকেতগুলো মিলছে।',
          advice: 'সাধারণ চাষের কাজ করতে পারেন, তবে সরকারি IMD খবরও দেখুন।',
        },
        CAUTION: {
          label: 'বড় কাজের আগে অতিরিক্ত সতর্ক থাকুন',
          summary: 'আবহাওয়ার সংকেতে অমিল আছে, বাস্তব বৃষ্টি ভিন্ন হতে পারে।',
          advice: 'সার বা কীটনাশক স্প্রে ও ফসল কাটার আগে পরের আপডেটের অপেক্ষা করুন।',
        },
        ABSTAIN: {
          label: 'এখনও নির্ভরযোগ্য যাচাই সম্ভব নয় (নমুনা)',
          summary: 'এটি কেবল একটি নমুনা যাচাই — মাঠের বড় সিদ্ধান্তের জন্য ব্যবহার করবেন না।',
          advice: 'স্প্রে, সেচ বা ফসল কাটার আগে আপনার ব্লক/পঞ্চায়েত ও সরকারি IMD আবহাওয়া বার্তা দেখুন।',
        },
      },
      whyLabel: 'সহজ কারণ:',
      whySynthetic: 'লাইভ গ্রামের আস্থা যাচাই এখনও চালু হয়নি — এটি অনুশীলন নমুনা দেখাচ্ছে।',
      whyPastExample: 'এটি অতীতের একটি আসল বৃষ্টির তুলনা, আজকের লাইভ পূর্বাভাস নয়।',
      whyCustom: 'আপনি নিজের পূর্বাভাস মান দিয়েছেন; পূর্ণ যাচাই মডেল এখনও চালু নয় তাই সরকারি IMD বার্তা দেখুন।',
      whyAreaOk: 'উপ-অববাহিকা গবেষণা মডেল v2.1 সম্ভাব্য বৃষ্টির পার্থক্য (± মিমি) দেখিয়েছে; এটি সরকারি সতর্কবার্তা নয়।',
      whyAreaAbstain: 'এই উপ-অববাহিকার মডেল ফাইল লোড না থাকায় CASTGUARD নিরাপদভাবে বিরত আছে।',
      backendGroupLabel: 'নমুনা, নিজস্ব ও আগের যাচাই',
      areaGroupLabel: '২৫টি নদী উপ-অববাহিকা এলাকা (বৃষ্টি নির্দেশিকা)',
      customCheckLabel: 'নিজস্ব বৃষ্টির পূর্বাভাস যাচাই (৫টি মান দিন)',
      areaBadgeOk: 'উপ-অববাহিকার বৃষ্টির পার্থক্য নির্দেশিকা প্রস্তুত',
      areaSummaryOk: 'এটি গবেষণা অনুমান মাত্র — আসল বৃষ্টি নিচের সম্ভাব্য সীমার মধ্যে বদলাতে পারে।',
      areaAdviceOk: 'স্প্রে, সেচ বা ফসল কাটার আগে আপনার ব্লক/পঞ্চায়েত ও সরকারি IMD আবহাওয়া বার্তা অবশ্যই দেখুন।',
      whereLabel: 'স্থান',
      whereValue: 'জলপাইগুড়ির কাছের একটি ছোট বিন্দু (সমগ্র তিস্তা অববাহিকা নয়)',
      whenLabel: 'সময়সীমা (স্থানীয় সময়)',
      rainLabel: 'বৃষ্টির তথ্য',
      rainMissing: 'এই অনুশীলন নমুনায় বৃষ্টির পরিমাণ দেওয়া নেই।',
      rainPastPrefix: 'পূর্বাভাস:',
      rainPastVs: '· আসল বৃষ্টি:',
      rainPastUnit: 'মিমি',
      safetyTitle: 'কৃষকদের জন্য জরুরি পরামর্শ:',
      safetyBody: 'সবসময় সরকারি IMD আবহাওয়া ও বন্যার সতর্কবার্তা এবং স্থানীয় প্রশাসনের নির্দেশ মেনে চলুন।',
      switchBackHint: 'সম্পূর্ণ বৈজ্ঞানিক তথ্য ও টেবিল দেখতে চান?',
    },
    errorTitle: 'ব্যাকএন্ড নির্ভরযোগ্যতা সেবার সাথে সংযোগ করা যায়নি।',
    errorHint:
      'পোর্ট 8000-এ ব্যাকএন্ড চালু আছে কি না দেখুন, অথবা পূর্ববর্তী যাচাইকৃত নথি ও সরকারি IMD বুলেটিন দেখুন।',
    tryAgain: 'আবার চেষ্টা করুন',
    emptyCases: 'ব্যাকএন্ড সেবা থেকে কোনো রিপ্লে কেস পাওয়া যায়নি।',
    checkAgain: 'আবার দেখুন',
  },

  hi: {
    code: 'hi',
    nativeLabel: 'हिन्दी (Hindi — Draft)',
    isDraft: true,
    draftNotice:
      'Draft translation (हिन्दी) — आधिकारिक शब्दावली समीक्षा लंबित है। महत्वपूर्ण निर्णय के लिए अंग्रेज़ी और IMD बुलेटिन से मिलान करें।',
    subtitle: 'वर्षा पूर्वानुमान विश्वसनीयता जांच (पूर्वानुमान जारी नहीं करता)',
    modeSyntheticBadge: 'सिंथेटिक डेमो · अनुसंधान प्रोटोटाइप',
    modeValidatedBadge: 'सत्यापित मॉडल · केवल परामर्श',
    languageLabel: 'भाषा / Language',
    largeTextLabel: 'Aa+ बड़ा टेक्स्ट',
    highContrastLabel: 'हाई कंट्रास्ट',
    disclaimerStrip:
      'IMD/CWC की आधिकारिक चेतावनियों का पूरक है, विकल्प नहीं। यह बाढ़ की भविष्यवाणी नहीं है। कम त्रुटि जोखिम ≠ कम बाढ़ जोखिम।',
    nav: {
      dashboard: 'डैशबोर्ड',
      history: 'केस इतिहास',
      provenance: 'स्रोत एवं प्रमाण',
      methodology: 'पद्धति और सीमा',
      research: 'डेटासेट स्थिति',
    },
    caseLabel: 'नमूना या सत्यापित केस चुनें',
    checkButton: 'पुनः जांचें',
    checkingButton: 'जांच हो रही है…',
    loadingText: 'पूर्वानुमान विश्वसनीयता की जांच हो रही है…',
    recordTitle: 'पूर्वानुमान विश्वास जांच',
    dashboardQuestion: 'क्या आज के वर्षा पूर्वानुमान पर भरोसा किया जा सकता है?',
    pointVsBasinNote: 'केवल एक 0.25° ग्रिड बिंदु — तीस्ता बेसिन औसत नहीं।',
    locationLabel: 'स्थान क्षेत्र',
    issuedLabel: 'जारी समय',
    validWindowLabel: 'मान्य अवधि',
    leadTimeLabel: 'लीड टाइम',
    hoursAheadSuffix: 'घंटे',
    forecastValueLabel: 'पूर्वानुमानित वर्षा',
    sourceVersionLabel: 'स्रोत और संस्करण',
    observedValueLabel: 'मापी गई वर्षा (IMD)',
    signedErrorLabel: 'त्रुटि (पूर्वानुमान − माप)',
    datasetModelVersionLabel: 'डेटासेट / मॉडल ID',
    missingValueText: '— (उपलब्ध नहीं / रोका गया)',
    pastOnlyNote: 'मापी गई वर्षा और त्रुटि केवल पिछले सत्यापित मामलों में दिखती है।',
    pBustLabel: 'कैलिब्रेटेड P(BUST)',
    abstainReasonTitle: 'विश्वसनीयता रेटिंग न देने का कारण:',
    decisionReasons: {
      SYNTHETIC_DEMO_UNVALIDATED:
        'सिंथेटिक डेमो मोड — इस स्थान/स्थिति के लिए विश्वसनीयता मॉडल अभी सत्यापित नहीं है (p_bust: null)।',
      NO_VALIDATED_MODEL:
        'इस स्थान या चर के लिए अभी सत्यापित मॉडल मौजूद नहीं है।',
      TRUST_VALIDATED: 'सत्यापित सीमा के भीतर कोई बड़ी त्रुटि का संकेत नहीं।',
      CAUTION_VALIDATED:
        'बड़ी पूर्वानुमान त्रुटि का उच्च जोखिम — निर्णय से पहले IMD अवलोकनों से सत्यापित करें।',
      ABSTAIN_BACKEND: 'पर्याप्त सत्यापित डेटा नहीं या समर्थित दायरे से बाहर।',
    },
    badges: {
      TRUST: {
        symbol: '✓',
        shortTag: 'TRUST (सीमित)',
        badgeLabel: 'कोई बड़ा त्रुटि संकेत नहीं',
        srText: 'कोई बड़ा त्रुटि संकेत नहीं: सत्यापित दायरे में सामान्य',
        oneLineSummary: 'सत्यापित दायरे में कोई बड़ा त्रुटि संकेत नहीं मिला।',
        guidance:
          'नियमित जांच के साथ पूर्वानुमान का उपयोग करें। कम त्रुटि जोखिम का अर्थ कम बाढ़ जोखिम नहीं है।',
      },
      CAUTION: {
        symbol: '⚠',
        shortTag: 'सावधानी (CAUTION)',
        badgeLabel: 'सावधानी (CAUTION)',
        srText: 'सावधानी: बड़ी पूर्वानुमान त्रुटि का जोखिम — IMD डेटा से जांच करें',
        oneLineSummary: 'बड़ी त्रुटि का जोखिम अधिक है — IMD अवलोकन से जांचें।',
        guidance: 'संचालन निर्णय से पहले आधिकारिक IMD और CWC बुलेटिन देखें।',
      },
      ABSTAIN: {
        symbol: '–',
        shortTag: 'ABSTAIN',
        badgeLabel: 'ABSTAIN — मूल्यांकन नहीं',
        srText: 'विश्वसनीयता का मूल्यांकन नहीं किया गया',
        oneLineSummary: 'विश्वसनीयता आकलित नहीं — सिंथेटिक डेमो या अपर्याप्त सत्यापित डेटा।',
        guidance: 'इसे सुरक्षित न मानें। सीधे आधिकारिक IMD और CWC सूचनाओं का पालन करें।',
      },
    },
    backendReasonCodes: {
      NO_ELEVATED_SIGNAL: 'सिंथेटिक संकेतक सामान्य सीमा में हैं।',
      ELEVATED_DISAGREEMENT: 'सिंथेटिक रिप्ले इनपुट में असहमति पाई गई।',
      INPUT_INCOMPLETE: 'आवश्यक इनपुट डेटा अपूर्ण था।',
      OUT_OF_SUPPORTED_SCOPE: 'मामला समर्थित दायरे से बाहर है।',
    },
    glossaryTitle: 'प्रमुख शब्दों की व्याख्या',
    glossary: [
      {
        term: 'Bust (बड़ी चूक)',
        plain: 'पूर्वानुमानित वर्षा और बाद में मापी गई वर्षा में बड़ा अंतर।',
        technical: 'बड़ी निरपेक्ष त्रुटि |forecast_mm − observed_mm|।',
      },
      {
        term: 'Abstain (रोकना)',
        plain: 'अनुमान लगाने के बजाय प्रणाली जानबूझकर रेटिंग रोकती है।',
        technical: 'p_bust = null या गैर-सत्यापित/सिंथेटिक मोड होने पर अनिवार्य।',
      },
      {
        term: 'Lead time (लीड टाइम)',
        plain: 'पूर्वानुमान जारी होने से वर्षा अवधि समाप्त होने तक का समय।',
        technical: 'GEFSv12 00Z से IMD 03:00 UTC (+3h से +27h)।',
      },
      {
        term: 'Accumulation window (संचय अवधि)',
        plain: '24 घंटे की वर्षा माप अवधि (08:30 IST पर समाप्त)।',
        technical: 'IMD दैनिक तिथि D = 03:00 UTC (08:30 IST) पर समाप्त 24 घंटे।',
      },
    ],
    kishan: {
      modeButton: 'किसान मोड',
      exitButton: 'सामान्य डैशबोर्ड पर जाएं',
      headerBadge: 'सरल किसान दृश्य',
      title: 'किसान मौसम भरोसा सहायक',
      subtitle: 'खेती के काम से पहले आज के बारिश पूर्वानुमान की जांच करने का आसान तरीका।',
      selectLabel: 'जांच के लिए चुनें',
      demoOptionSuffix: 'अभ्यास नमूना',
      pastExampleLabel: 'पिछली बारिश का असली उदाहरण (10 जुलाई 2019 — जलपाईगुड़ी)',
      checkButton: 'अभी जांचें',
      question: 'क्या आज खेत के काम के लिए इस मौसम पूर्वानुमान पर भरोसा किया जा सकता है?',
      badges: {
        TRUST: {
          label: 'पूर्वानुमान स्थिर लग रहा है',
          summary: 'इस जांच में मौसम के संकेत आपस में मिल रहे हैं।',
          advice: 'आप सामान्य खेती का काम कर सकते हैं, साथ ही आधिकारिक IMD समाचार भी देखें।',
        },
        CAUTION: {
          label: 'बड़े काम से पहले अतिरिक्त सावधानी रखें',
          summary: 'मौसम संकेतों में अंतर है, वास्तविक बारिश अलग हो सकती है।',
          advice: 'दवा/खाद छिड़काव या कटाई से पहले अगले अपडेट का इंतजार करें।',
        },
        ABSTAIN: {
          label: 'अभी भरोसेमंद जांच उपलब्ध नहीं (नमूना)',
          summary: 'यह केवल अभ्यास नमूना है — खेती का बड़ा फैसला इस पर न लें।',
          advice: 'सिंचाई, छिड़काव या कटाई से पहले अपने ब्लॉक/पंचायत और सरकारी IMD सूचना जरूर देखें।',
        },
      },
      whyLabel: 'सरल कारण:',
      whySynthetic: 'लाइव गांव-स्तर की जांच अभी चालू नहीं है — यह केवल एक नमूना दिखा रहा है।',
      whyPastExample: 'यह पुराने रिकॉर्ड की असली तुलना है, आज का लाइव पूर्वानुमान नहीं।',
      whyCustom: 'आपने कस्टम बारिश मान दर्ज किए हैं; पूर्ण भरोसा मॉडल अभी सक्रिय नहीं है इसलिए IMD सूचना देखें।',
      whyAreaOk: 'उप-बेसिन शोध मॉडल v2.1 ने संभावित बारिश अंतर (± मिमी) दिखाया है; यह बाढ़ चेतावनी नहीं है।',
      whyAreaAbstain: 'उप-बेसिन मॉडल फ़ाइल लोड नहीं है, इसलिए CASTGUARD सुरक्षित रूप से निर्णय नहीं देता।',
      backendGroupLabel: 'नमूना, कस्टम और पिछली जांच',
      areaGroupLabel: '25 नदी उप-बेसिन स्थान (बारिश गाइड)',
      customCheckLabel: 'कस्टम बारिश पूर्वानुमान जांच (5 मान दर्ज करें)',
      areaBadgeOk: 'उप-बेसिन बारिश अंतर गाइड तैयार है',
      areaSummaryOk: 'केवल शोध अनुमान — वास्तविक बारिश नीचे दिखाए गए संभावित दायरे में बदल सकती है।',
      areaAdviceOk: 'सिंचाई, छिड़काव या कटाई से पहले अपने ब्लॉक/पंचायत और सरकारी IMD सूचना जरूर देखें।',
      whereLabel: 'स्थान',
      whereValue: 'जलपाईगुड़ी के पास एक छोटा बिंदु (पूरा बेसिन नहीं)',
      whenLabel: 'समय अवधि (स्थानीय समय)',
      rainLabel: 'बारिश जानकारी',
      rainMissing: 'इस अभ्यास नमूने में बारिश की मात्रा शामिल नहीं है।',
      rainPastPrefix: 'अनुमानित बारिश:',
      rainPastVs: '· वास्तविक बारिश:',
      rainPastUnit: 'मिमी',
      safetyTitle: 'किसानों के लिए जरूरी सलाह:',
      safetyBody: 'हमेशा सरकारी IMD मौसम व बाढ़ सूचनाओं और स्थानीय प्रशासन का पालन करें।',
      switchBackHint: 'पूरा तकनीकी और वैज्ञानिक डेटा देखना चाहते हैं?',
    },
    errorTitle: 'बैकएंड सेवा से संपर्क नहीं हो सका।',
    errorHint: 'पोर्ट 8000 पर बैकएंड जांचें या ऐतिहासिक रिकॉर्ड व IMD बुलेटिन देखें।',
    tryAgain: 'पुनः प्रयास करें',
    emptyCases: 'बैकएंड से कोई रिप्ले केस प्राप्त नहीं हुआ।',
    checkAgain: 'फिर जांचें',
  },

  ne: {
    code: 'ne',
    nativeLabel: 'नेपाली (Nepali — Draft)',
    isDraft: true,
    draftNotice:
      'Draft translation (नेपाली) — आधिकारिक समीक्षा बाँकी छ। महत्वपूर्ण निर्णयका लागि अंग्रेजी र IMD सूचना हेर्नुहोस्।',
    subtitle: 'वर्षा पूर्वानुमान विश्वसनीयता जाँच (पूर्वानुमान उत्पादन गर्दैन)',
    modeSyntheticBadge: 'सिन्थेटिक डेमो · अनुसन्धान प्रोटोटाइप',
    modeValidatedBadge: 'प्रमाणित मोडेल · सल्लाह मात्र',
    languageLabel: 'भाषा / Language',
    largeTextLabel: 'Aa+ ठूलो अक्षर',
    highContrastLabel: 'उच्च कन्ट्रास्ट',
    disclaimerStrip:
      'IMD/CWC का आधिकारिक सूचनाको पूरक हो, विकल्प होइन। यो बाढी भविष्यवाणी होइन। कम त्रुटि जोखिम ≠ कम बाढी जोखिम।',
    nav: {
      dashboard: 'ड्यासबोर्ड',
      history: 'केस इतिहास',
      provenance: 'स्रोत र प्रमाण',
      methodology: 'विधि र सीमा',
      research: 'डेटासेट स्थिति',
    },
    caseLabel: 'नमुना वा प्रमाणित केस छान्नुहोस्',
    checkButton: 'पुनः जाँच गर्नुहोस्',
    checkingButton: 'जाँच हुँदैछ…',
    loadingText: 'पूर्वानुमान विश्वसनीयता जाँच हुँदैछ…',
    recordTitle: 'पूर्वानुमान विश्वास जाँच',
    dashboardQuestion: 'के आजको वर्षा पूर्वानुमानमा भर पर्न सकिन्छ?',
    pointVsBasinNote: 'एउटा मात्र 0.25° ग्रिड बिन्दु — टिस्टा बेसिन औसत होइन।',
    locationLabel: 'स्थान दायरा',
    issuedLabel: 'जारी समय',
    validWindowLabel: 'मान्य अवधि',
    leadTimeLabel: 'लिड टाइम',
    hoursAheadSuffix: 'घण्टा',
    forecastValueLabel: 'पूर्वानुमानित वर्षा',
    sourceVersionLabel: 'स्रोत र संस्करण',
    observedValueLabel: 'मापन गरिएको वर्षा (IMD)',
    signedErrorLabel: 'त्रुटि (पूर्वानुमान − मापन)',
    datasetModelVersionLabel: 'डेटासेट / मोडेल ID',
    missingValueText: '— (उपलब्ध छैन / रोकिएको)',
    pastOnlyNote: 'मापन र त्रुटि विगतका प्रमाणित केसहरूमा मात्र देखाइन्छ।',
    pBustLabel: 'क्यालिब्रेटेड P(BUST)',
    abstainReasonTitle: 'मूल्याङ्कन नगरिनुको कारण:',
    decisionReasons: {
      SYNTHETIC_DEMO_UNVALIDATED:
        'सिन्थेटिक डेमो मोड — विश्वसनीयता मोडेल अझै प्रमाणित छैन (p_bust: null)।',
      NO_VALIDATED_MODEL: 'यो स्थानको लागि प्रमाणित मोडेल अझै छैन।',
      TRUST_VALIDATED: 'प्रमाणित दायराभित्र उच्च त्रुटि संकेत भेटिएन।',
      CAUTION_VALIDATED:
        'ठूलो पूर्वानुमान त्रुटिको उच्च जोखिम — IMD अवलोकनसँग जाँच गर्नुहोस्।',
      ABSTAIN_BACKEND: 'पर्याप्त प्रमाणित डेटा छैन वा दायरा बाहिर छ।',
    },
    badges: {
      TRUST: {
        symbol: '✓',
        shortTag: 'TRUST (सीमित)',
        badgeLabel: 'उच्च त्रुटि संकेत छैन',
        srText: 'उच्च त्रुटि संकेत छैन: प्रमाणित दायराभित्र सामान्य',
        oneLineSummary: 'प्रमाणित दायराभित्र उच्च त्रुटि संकेत भेटिएन।',
        guidance: 'सामान्य जाँचसँगै प्रयोग गर्नुहोस्। कम त्रुटि जोखिम = कम बाढी जोखिम होइन।',
      },
      CAUTION: {
        symbol: '⚠',
        shortTag: 'सावधानी (CAUTION)',
        badgeLabel: 'सावधानी (CAUTION)',
        srText: 'सावधानी: ठूलो त्रुटि जोखिम — IMD डेटासँग मिलाउनुहोस्',
        oneLineSummary: 'ठूलो त्रुटिको जोखिम बढी छ — IMD सँग जाँच गर्नुहोस्।',
        guidance: 'निर्णयअघि आधिकारिक IMD र CWC सूचना हेर्नुहोस्।',
      },
      ABSTAIN: {
        symbol: '–',
        shortTag: 'ABSTAIN',
        badgeLabel: 'ABSTAIN — मूल्याङ्कन स्थगित',
        srText: 'विश्वसनीयता मूल्याङ्कन गरिएन',
        oneLineSummary: 'विश्वसनीयता मूल्याङ्कन गरिएन — सिन्थेटिक डेमो वा अपूर्ण डेटा।',
        guidance: 'यसलाई सुरक्षित नमान्नुहोस्। आधिकारिक IMD र CWC बुलेटिन पालना गर्नुहोस्।',
      },
    },
    backendReasonCodes: {
      NO_ELEVATED_SIGNAL: 'सिन्थेटिक सूचकहरू सामान्य दायरामा छन्।',
      ELEVATED_DISAGREEMENT: 'सिन्थेटिक रिप्ले सूचकहरूमा असहमति देखियो।',
      INPUT_INCOMPLETE: 'आवश्यक डेटा अपूर्ण थियो।',
      OUT_OF_SUPPORTED_SCOPE: 'यो केस दायरा बाहिर छ।',
    },
    glossaryTitle: 'मुख्य शब्दहरूको सरल परिचय',
    glossary: [
      {
        term: 'Bust (ठूलो त्रुटि)',
        plain: 'पूर्वानुमान र पछि नापिएको वर्षाबीचको ठूलो भिन्नता।',
        technical: 'अत्यधिक निरपेक्ष त्रुटि |forecast_mm − observed_mm|।',
      },
      {
        term: 'Abstain (स्थगन)',
        plain: 'अनुमान नगरी मूल्याङ्कन रोक्ने सुरक्षित निर्णय।',
        technical: 'p_bust = null वा अपूर्ण/सिन्थेटिक मोडमा अनिवार्य।',
      },
      {
        term: 'Lead time',
        plain: 'पूर्वानुमान जारीदेखि अवधि समाप्त हुँदासम्मको समय।',
        technical: 'GEFSv12 00Z बाट IMD 03:00 UTC (+3h देखि +27h)।',
      },
      {
        term: 'Accumulation window',
        plain: '२४ घण्टे वर्षा मापन अवधि (०८:३० IST मा समाप्त)।',
        technical: 'IMD दैनिक मिति D = 03:00 UTC (08:30 IST) सम्मको २४ घण्टा।',
      },
    ],
    kishan: {
      modeButton: 'किसान मोड',
      exitButton: 'सामान्य ड्यासबोर्डमा फर्कनुहोस्',
      headerBadge: 'सरल किसान दृश्य',
      title: 'किसान मौसम विश्वास सहयोगी',
      subtitle: 'खेतको कामअघि आजको वर्षा पूर्वानुमान कत्तिको भरपर्दो छ हेर्ने सरल तरिका।',
      selectLabel: 'जाँचको लागि छान्नुहोस्',
      demoOptionSuffix: 'अभ्यास नमुना',
      pastExampleLabel: 'विगतको वास्तविक वर्षा उदाहरण (१० जुलाई २०१९)',
      checkButton: 'अहिले जाँच्नुहोस्',
      question: 'के आज खेतको कामका लागि यो मौसम पूर्वानुमानमा भर पर्न सकिन्छ?',
      badges: {
        TRUST: {
          label: 'पूर्वानुमान स्थिर देखिन्छ',
          summary: 'यस जाँचमा मौसम संकेतहरू मिल्दोजुल्दो छन्।',
          advice: 'सामान्य खेती काम गर्न सक्नुहुन्छ, तर आधिकारिक IMD सूचना पनि हेर्नुहोस्।',
        },
        CAUTION: {
          label: 'ठूलो कामअघि थप सावधानी अपनाउनुहोस्',
          summary: 'संकेतहरूमा भिन्नता छ, वास्तविक वर्षा फरक हुन सक्छ।',
          advice: 'मल/विषादी छर्कने वा बाली भित्र्याउने कामअघि अर्को अपडेट पर्खनुहोस्।',
        },
        ABSTAIN: {
          label: 'अहिले भरपर्दो जाँच उपलब्ध छैन (नमुना)',
          summary: 'यो अभ्यास नमुना मात्र हो — ठूलो निर्णयका लागि प्रयोग नगर्नुहोस्।',
          advice: 'सिँचाइ, छर्कने वा बाली भित्र्याउनुअघि स्थानीय IMD र कृषि/पञ्चायत सूचना हेर्नुहोस्।',
        },
      },
      whyLabel: 'सरल कारण:',
      whySynthetic: 'प्रत्यक्ष गाउँ-स्तर जाँच अझै सक्रिय छैन — अभ्यास नमुना देखाइँदैछ।',
      whyPastExample: 'यो विगतको वास्तविक वर्षाको तुलना हो, आजको प्रत्यक्ष पूर्वानुमान होइन।',
      whyCustom: 'तपाईंले आफ्नै वर्षा मान राख्नुभएको छ; पूर्ण विश्वास मोडेल सक्रिय नभएकाले IMD सूचना हेर्नुहोस्।',
      whyAreaOk: 'उप-बेसिन अनुसन्धान मोडेल v2.1 ले सम्भावित वर्षा अन्तर (± मिमी) देखाएको छ; यो बाढी चेतावनी होइन।',
      whyAreaAbstain: 'उप-बेसिन मोडेल फाइल लोड नभएकोले CASTGUARD सुरक्षित रूपमा मौन छ।',
      backendGroupLabel: 'नमुना, कस्टम र विगत जाँच',
      areaGroupLabel: '२५ नदी उप-बेसिन स्थानहरू (वर्षा गाइड)',
      customCheckLabel: 'कस्टम वर्षा पूर्वानुमान जाँच (५ मान राख्नुहोस्)',
      areaBadgeOk: 'उप-बेसिन वर्षा अन्तर गाइड तयार छ',
      areaSummaryOk: 'अनुसन्धान अनुमान मात्र — वास्तविक वर्षा तल देखाइएको सम्भावित दायरामा फरक पर्न सक्छ।',
      areaAdviceOk: 'सिँचाइ, छर्कने वा बाली भित्र्याउनुअघि स्थानीय IMD र कृषि/पञ्चायत सूचना हेर्नुहोस्।',
      whereLabel: 'स्थान',
      whereValue: 'जलपाइगुडी नजिकको एउटा सानो बिन्दु (पूरा बेसिन होइन)',
      whenLabel: 'समय अवधि (स्थानीय समय)',
      rainLabel: 'वर्षा विवरण',
      rainMissing: 'यस अभ्यास नमुनामा वर्षाको मात्रा राखिएको छैन।',
      rainPastPrefix: 'अनुमानित वर्षा:',
      rainPastVs: '· वास्तविक वर्षा:',
      rainPastUnit: 'मिमी',
      safetyTitle: 'किसानका लागि महत्वपूर्ण सल्लाह:',
      safetyBody: 'सधैं आधिकारिक IMD मौसम तथा बाढी सूचना र स्थानीय प्रशासनको निर्देशन पालना गर्नुहोस्।',
      switchBackHint: 'पूर्ण प्राविधिक र वैज्ञानिक डेटा हेर्न चाहनुहुन्छ?',
    },
    errorTitle: 'ब्याकएन्ड सेवासँग जडान हुन सकेन।',
    errorHint: 'पोर्ट 8000 मा ब्याकएन्ड जाँच गर्नुहोस् वा ऐतिहासिक रेकर्ड हेर्नुहोस्।',
    tryAgain: 'पुनः प्रयास गर्नुहोस्',
    emptyCases: 'ब्याकएन्डबाट कुनै रिप्ले केस प्राप्त भएन।',
    checkAgain: 'फेरि जाँच गर्नुहोस्',
  },
};

export function resolveInitialLanguage(): LanguageCode {
  if (typeof window !== 'undefined') {
    const raw = new URLSearchParams(window.location.search).get('lang')?.trim().toLowerCase();
    if (raw === 'en' || raw === 'bn' || raw === 'hi' || raw === 'ne') {
      return raw;
    }
  }
  return 'en';
}
