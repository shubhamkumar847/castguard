import type { ReliabilityState } from '../types/reliability';

export type LanguageCode = 'en' | 'hi' | 'bn' | 'ne';

export interface LanguageStrings {
  code: LanguageCode;
  nativeLabel: string;
  isDraft: boolean;
  draftNotice: string;
  subtitle: string;
  languageLabel: string;
  syntheticPrefix: string;
  syntheticBody: string;
  villageTitle: string;
  villageNote: string;
  caseLabel: string;
  checkButton: string;
  checkingButton: string;
  loadingText: string;
  question: string;
  states: Record<
    ReliabilityState,
    {
      badgeLabel: string;
      headline: string;
      explanation: string;
      nextStep: string;
    }
  >;
  whyStatus: string;
  reasons: Record<string, string>;
  windowTitle: string;
  issuedLabel: string;
  validUntilLabel: string;
  hoursAheadSuffix: string;
  multiDayUnavailable: string;
  importantLabel: string;
  reliabilityDifference: string;
  imdPrefix: string;
  imdName: string;
  imdSuffix: string;
  expertSummary: string;
  errorTitle: string;
  errorHint: string;
  tryAgain: string;
  emptyCases: string;
  checkAgain: string;
}

export const TRANSLATIONS: Record<LanguageCode, LanguageStrings> = {
  en: {
    code: 'en',
    nativeLabel: 'English',
    isDraft: false,
    draftNotice: '',
    subtitle: 'Forecast reliability check',
    languageLabel: 'Language',
    syntheticPrefix: 'Synthetic demo replay only',
    syntheticBody:
      'this prototype does not use live weather data, predict rain/flooding, or issue official warnings.',
    villageTitle: 'Village / district selection:',
    villageNote:
      'Not available yet. The current backend API scores saved replay case IDs instead of village names.',
    caseLabel: 'Demo replay case',
    checkButton: 'Check Forecast Reliability',
    checkingButton: 'Checking reliability…',
    loadingText: 'Checking forecast reliability…',
    question: 'Can I rely on this forecast enough to make a decision for my field?',
    states: {
      TRUST: {
        badgeLabel: 'Consistent in this check',
        headline: 'This forecast looks consistent in our check',
        explanation:
          'Available forecast signals agree with each other in this check. This does not guarantee exact weather outcomes.',
        nextStep:
          'You can use the forecast for routine field planning, while still checking official IMD weather updates.',
      },
      CAUTION: {
        badgeLabel: 'Use with extra caution',
        headline: 'Use this forecast with extra caution',
        explanation:
          'Forecast signals disagree more than usual for this window, so weather outcomes may differ from the forecast.',
        nextStep:
          'Wait for the next forecast update or verify with another trusted source before major field work (such as spraying, irrigation, or harvesting).',
      },
      ABSTAIN: {
        badgeLabel: 'Cannot assess reliably',
        headline: 'We can’t assess this forecast reliably with the information available.',
        explanation:
          'Required forecast information is missing or outside what this check supports. Never treat this as safe or low risk.',
        nextStep:
          'Do not rely on this check for field decisions. Follow official IMD weather and flood warnings.',
      },
    },
    whyStatus: 'Why this status:',
    reasons: {
      NO_ELEVATED_SIGNAL: 'Forecast signals are within normal synthetic check limits.',
      ELEVATED_DISAGREEMENT:
        'Different forecast indicators disagree more than usual for this time window.',
      INPUT_INCOMPLETE: 'Some required forecast data was missing at issue time.',
      OUT_OF_SUPPORTED_SCOPE:
        'Conditions fall outside what this prototype check is designed to cover.',
    },
    windowTitle: 'Checked forecast window',
    issuedLabel: 'Issued:',
    validUntilLabel: 'Valid until:',
    hoursAheadSuffix: 'hours ahead',
    multiDayUnavailable:
      'Multi-day forecast outlook is not available yet — this API checks one replay window at a time and does not supply weather amounts.',
    importantLabel: 'Important:',
    reliabilityDifference:
      'Forecast reliability tells you how trustworthy the weather forecast looks — not whether rain or flooding will occur.',
    imdPrefix: 'For severe weather or flood safety: Always follow official',
    imdName: 'India Meteorological Department (IMD)',
    imdSuffix: 'warnings and local authorities.',
    expertSummary: 'Expert details (technical state, reason codes & provenance)',
    errorTitle: 'Could not reach the forecast reliability service.',
    errorHint:
      'Check that the backend is running on port 8000, or rely on official IMD warnings.',
    tryAgain: 'Try Again',
    emptyCases: 'No replay cases are available from the backend service right now.',
    checkAgain: 'Check Again',
  },

  hi: {
    code: 'hi',
    nativeLabel: 'हिन्दी (Hindi — Draft)',
    isDraft: true,
    draftNotice:
      'Draft translation — native accuracy review pending. Please verify critical safety wording against English and official IMD notices.',
    subtitle: 'मौसम पूर्वानुमान विश्वसनीयता जांच',
    languageLabel: 'भाषा / Language',
    syntheticPrefix: 'केवल सिंथेटिक डेमो रिप्ले',
    syntheticBody:
      'यह प्रोटोटाइप लाइव मौसम डेटा का उपयोग नहीं करता, बारिश या बाढ़ की भविष्यवाणी नहीं करता, और आधिकारिक चेतावनी जारी नहीं करता।',
    villageTitle: 'गाँव / जिला चयन:',
    villageNote:
      'अभी उपलब्ध नहीं है। वर्तमान बैकएंड API गाँव के नाम के बजाय सहेजे गए डेमो केस ID की जांच करता है।',
    caseLabel: 'डेमो रिप्ले केस',
    checkButton: 'पूर्वानुमान की विश्वसनीयता जांचें',
    checkingButton: 'जांच हो रही है…',
    loadingText: 'पूर्वानुमान की विश्वसनीयता जांची जा रही है…',
    question: 'क्या मैं अपने खेत के फैसले के लिए इस पूर्वानुमान पर भरोसा कर सकता हूँ?',
    states: {
      TRUST: {
        badgeLabel: 'इस जांच में स्थिर',
        headline: 'इस जांच में यह पूर्वानुमान सुसंगत दिखता है',
        explanation:
          'उपलब्ध मौसम संकेत इस जांच में आपस में सहमत हैं। यह सटीक मौसम की गारंटी नहीं देता।',
        nextStep:
          'आप सामान्य खेती की योजना के लिए पूर्वानुमान का उपयोग कर सकते हैं, और आधिकारिक IMD अपडेट भी देखते रहें।',
      },
      CAUTION: {
        badgeLabel: 'अतिरिक्त सावधानी से उपयोग करें',
        headline: 'इस पूर्वानुमान का उपयोग अतिरिक्त सावधानी से करें',
        explanation:
          'इस समय के लिए मौसम संकेतों में सामान्य से अधिक असहमति है, इसलिए वास्तविक मौसम अलग हो सकता है।',
        nextStep:
          'छिड़काव, सिंचाई या कटाई जैसे बड़े खेत के काम से पहले अगले अपडेट की प्रतीक्षा करें या अन्य विश्वसनीय स्रोत से जांच करें।',
      },
      ABSTAIN: {
        badgeLabel: 'भरोसेमंद आकलन संभव नहीं',
        headline: 'उपलब्ध जानकारी के आधार पर हम इस पूर्वानुमान का भरोसेमंद आकलन नहीं कर सकते।',
        explanation:
          'जरूरी जानकारी अधूरी है या इस जांच की सीमा से बाहर है। इसे कभी भी सुरक्षित या कम जोखिम न मानें।',
        nextStep:
          'खेत के फैसले के लिए इस जांच पर निर्भर न रहें। आधिकारिक IMD मौसम और बाढ़ चेतावनियों का पालन करें।',
      },
    },
    whyStatus: 'यह स्थिति क्यों:',
    reasons: {
      NO_ELEVATED_SIGNAL: 'मौसम संकेत सामान्य सिंथेटिक जांच सीमा के भीतर हैं।',
      ELEVATED_DISAGREEMENT: 'इस समय अवधि में विभिन्न पूर्वानुमान संकेतों में अधिक अंतर है।',
      INPUT_INCOMPLETE: 'जारी करने के समय कुछ आवश्यक मौसम डेटा उपलब्ध नहीं था।',
      OUT_OF_SUPPORTED_SCOPE: 'मौजूदा स्थितियाँ इस प्रोटोटाइप जांच की सीमा से बाहर हैं।',
    },
    windowTitle: 'जांची गई पूर्वानुमान अवधि',
    issuedLabel: 'जारी समय:',
    validUntilLabel: 'मान्य अवधि:',
    hoursAheadSuffix: 'घंटे आगे',
    multiDayUnavailable:
      'कई दिनों का पूर्वानुमान अभी उपलब्ध नहीं है — यह API एक बार में एक ही अवधि की जांच करता है और मौसम की मात्रा नहीं बताता।',
    importantLabel: 'महत्वपूर्ण:',
    reliabilityDifference:
      'पूर्वानुमान विश्वसनीयता यह बताती है कि मौसम पूर्वानुमान कितना भरोसेमंद दिखता है — यह नहीं कि बारिश या बाढ़ आएगी या नहीं।',
    imdPrefix: 'गंभीर मौसम या बाढ़ सुरक्षा के लिए: हमेशा आधिकारिक',
    imdName: 'भारत मौसम विज्ञान विभाग (IMD)',
    imdSuffix: 'की चेतावनियों और स्थानीय प्रशासन के निर्देशों का पालन करें।',
    expertSummary: 'विशेषज्ञ विवरण (तकनीकी स्थिति, कारण कोड और स्रोत)',
    errorTitle: 'पूर्वानुमान विश्वसनीयता सेवा से संपर्क नहीं हो सका।',
    errorHint:
      'जांचें कि बैकएंड पोर्ट 8000 पर चल रहा है, या आधिकारिक IMD चेतावनियों का पालन करें।',
    tryAgain: 'पुनः प्रयास करें',
    emptyCases: 'अभी बैकएंड सेवा में कोई रिप्ले केस उपलब्ध नहीं है।',
    checkAgain: 'फिर से जांचें',
  },

  bn: {
    code: 'bn',
    nativeLabel: 'বাংলা (Bengali — Draft)',
    isDraft: true,
    draftNotice:
      'Draft translation — native accuracy review pending. Please verify critical safety wording against English and official IMD notices.',
    subtitle: 'আবহাওয়া পূর্বাভাস নির্ভরযোগ্যতা যাচাই',
    languageLabel: 'ভাষা / Language',
    syntheticPrefix: 'শুধুমাত্র সিন্থেটিক ডেমো রিপ্লে',
    syntheticBody:
      'এই প্রোটোটাইপটি লাইভ আবহাওয়া তথ্য ব্যবহার করে না, বৃষ্টি বা বন্যার পূর্বাভাস দেয় না এবং সরকারি সতর্কতা জারি করে না।',
    villageTitle: 'গ্রাম / জেলা নির্বাচন:',
    villageNote:
      'এখনও উপলব্ধ নয়। বর্তমান ব্যাকএন্ড API গ্রামের নামের বদলে সংরক্ষিত ডেমো কেস ID যাচাই করে।',
    caseLabel: 'ডেমো রিপ্লে কেস',
    checkButton: 'পূর্বাভাসের নির্ভরযোগ্যতা যাচাই করুন',
    checkingButton: 'যাচাই করা হচ্ছে…',
    loadingText: 'পূর্বাভাসের নির্ভরযোগ্যতা যাচাই করা হচ্ছে…',
    question: 'আমি কি আমার ক্ষেতের সিদ্ধান্তের জন্য এই পূর্বাভাসের ওপর ভরসা করতে পারি?',
    states: {
      TRUST: {
        badgeLabel: 'এই যাচাইয়ে সামঞ্জস্যপূর্ণ',
        headline: 'এই যাচাইয়ে পূর্বাভাসটি সামঞ্জস্যপূর্ণ মনে হচ্ছে',
        explanation:
          'উপলব্ধ সংকেতগুলো এই যাচাইয়ে পরস্পরের সাথে মিলছে। তবে এটি নির্দিষ্ট আবহাওয়ার নিশ্চয়তা দেয় না।',
        nextStep:
          'আপনি সাধারণ মাঠপর্যায়ের পরিকল্পনায় পূর্বাভাসটি ব্যবহার করতে পারেন এবং সরকারি IMD আপডেটও অনুসরণ করুন।',
      },
      CAUTION: {
        badgeLabel: 'অতিরিক্ত সতর্কতার সাথে ব্যবহার করুন',
        headline: 'এই পূর্বাভাসটি অতিরিক্ত সতর্কতার সাথে ব্যবহার করুন',
        explanation:
          'এই সময়ের জন্য আবহাওয়া সংকেতগুলোর মধ্যে স্বাভাবিকের চেয়ে বেশি অমিল রয়েছে, তাই বাস্তব আবহাওয়া ভিন্ন হতে পারে।',
        nextStep:
          'স্প্রে করা, সেচ বা ফসল কাটার মতো বড় সিদ্ধান্তের আগে পরবর্তী আপডেটের অপেক্ষা করুন বা অন্য নির্ভরযোগ্য সূত্র যাচাই করুন।',
      },
      ABSTAIN: {
        badgeLabel: 'নির্ভরযোগ্য মূল্যায়ন সম্ভব নয়',
        headline: 'উপলব্ধ তথ্যের ভিত্তিতে আমরা এই পূর্বাভাসটি নির্ভরযোগ্যভাবে মূল্যায়ন করতে পারছি না।',
        explanation:
          'প্রয়োজনীয় তথ্য অনুপস্থিত বা এই যাচাইয়ের আওতার বাইরে। এটিকে কখনোই নিরাপদ বা কম ঝুঁকি হিসেবে ধরে নেবেন না।',
        nextStep:
          'মাঠের সিদ্ধান্তের জন্য এই যাচাইয়ের ওপর নির্ভর করবেন না। সরকারি IMD আবহাওয়া ও বন্যার সতর্কতা অনুসরণ করুন।',
      },
    },
    whyStatus: 'এই অবস্থার কারণ:',
    reasons: {
      NO_ELEVATED_SIGNAL: 'পূর্বাভাস সংকেতগুলো স্বাভাবিক সিন্থেটিক সীমার মধ্যে রয়েছে।',
      ELEVATED_DISAGREEMENT: 'এই সময়সীমায় বিভিন্ন পূর্বাভাস সূচকের মধ্যে স্বাভাবিকের চেয়ে বেশি অমিল রয়েছে।',
      INPUT_INCOMPLETE: 'প্রকাশের সময় কিছু প্রয়োজনীয় পূর্বাভাস তথ্য অনুপস্থিত ছিল।',
      OUT_OF_SUPPORTED_SCOPE: 'বর্তমান অবস্থা এই প্রোটোটাইপ যাচাইয়ের নির্ধারিত সীমার বাইরে।',
    },
    windowTitle: 'যাচাইকৃত পূর্বাভাস সময়সীমা',
    issuedLabel: 'প্রকাশের সময়:',
    validUntilLabel: 'কার্যকর সময়:',
    hoursAheadSuffix: 'ঘণ্টা সামনে',
    multiDayUnavailable:
      'বহুদিনের পূর্বাভাস এখনও উপলব্ধ নয় — এই API একবারে একটি সময়সীমা যাচাই করে এবং আবহাওয়ার পরিমাণ দেয় না।',
    importantLabel: 'গুরুত্বপূর্ণ:',
    reliabilityDifference:
      'পূর্বাভাস নির্ভরযোগ্যতা বোঝায় আবহাওয়া পূর্বাভাসটি কতটা বিশ্বাসযোগ্য মনে হচ্ছে — বৃষ্টি বা বন্যা হবে কি না তা নয়।',
    imdPrefix: 'বিরূপ আবহাওয়া বা বন্যার নিরাপত্তার জন্য: সর্বদা সরকারি',
    imdName: 'ভারত আবহাওয়া বিভাগ (IMD)',
    imdSuffix: '-এর সতর্কবার্তা ও স্থানীয় প্রশাসনের নির্দেশ মানুন।',
    expertSummary: 'বিশেষজ্ঞ বিবরণ (প্রযুক্তিগত অবস্থা, কারণ কোড ও উৎস)',
    errorTitle: 'পূর্বাভাস নির্ভরযোগ্যতা সেবার সাথে সংযোগ করা যায়নি।',
    errorHint: 'ব্যাকএন্ড পোর্ট 8000-এ চালু আছে কি না দেখুন, অথবা সরকারি IMD সতর্কতা অনুসরণ করুন।',
    tryAgain: 'আবার চেষ্টা করুন',
    emptyCases: 'বর্তমানে ব্যাকএন্ড সেবায় কোনো রিপ্লে কেস উপলব্ধ নেই।',
    checkAgain: 'আবার দেখুন',
  },

  ne: {
    code: 'ne',
    nativeLabel: 'नेपाली (Nepali — Draft)',
    isDraft: true,
    draftNotice:
      'Draft translation — native accuracy review pending. Please verify critical safety wording against English and official IMD notices.',
    subtitle: 'मौसम पूर्वानुमान विश्वसनीयता जाँच',
    languageLabel: 'भाषा / Language',
    syntheticPrefix: 'सिन्थेटिक डेमो रिप्ले मात्र',
    syntheticBody:
      'यो प्रोटोटाइपले प्रत्यक्ष मौसम डेटा प्रयोग गर्दैन, वर्षा वा बाढीको भविष्यवाणी गर्दैन, र आधिकारिक चेतावनी जारी गर्दैन।',
    villageTitle: 'गाउँ / जिल्ला छनोट:',
    villageNote:
      'अहिले उपलब्ध छैन। हालको ब्याकएन्ड API ले गाउँको नामको सट्टा सुरक्षित गरिएको डेमो केस ID जाँच गर्दछ।',
    caseLabel: 'डेमो रिप्ले केस',
    checkButton: 'पूर्वानुमान विश्वसनीयता जाँच गर्नुहोस्',
    checkingButton: 'जाँच हुँदैछ…',
    loadingText: 'पूर्वानुमान विश्वसनीयता जाँच हुँदैछ…',
    question: 'के म मेरो खेतको निर्णयका लागि यो पूर्वानुमानमा भर पर्न सक्छु?',
    states: {
      TRUST: {
        badgeLabel: 'यो जाँचमा सुसंगत',
        headline: 'यो जाँचमा पूर्वानुमान सुसंगत देखिन्छ',
        explanation:
          'उपलब्ध मौसम संकेतहरू यस जाँचमा आपसमा मिल्दोजुल्दो छन्। यसले सटीक मौसमको ग्यारेन्टी दिँदैन।',
        nextStep:
          'तपाईं सामान्य खेती योजनाका लागि पूर्वानुमान प्रयोग गर्न सक्नुहुन्छ, र आधिकारिक IMD अपडेट पनि हेर्नुहोस्।',
      },
      CAUTION: {
        badgeLabel: 'थप सावधानीका साथ प्रयोग गर्नुहोस्',
        headline: 'यो पूर्वानुमान थप सावधानीका साथ प्रयोग गर्नुहोस्',
        explanation:
          'यस समय अवधिका लागि मौसम संकेतहरूमा सामान्यभन्दा बढी असहमति छ, त्यसैले वास्तविक मौसम फरक हुन सक्छ।',
        nextStep:
          'छर्कने, सिँचाइ वा बाली भित्र्याउने जस्ता ठूला कामअघि अर्को अपडेट पर्खनुहोस् वा अन्य भरपर्दो स्रोत जाँच गर्नुहोस्।',
      },
      ABSTAIN: {
        badgeLabel: 'भरपर्दो मूल्याङ्कन सम्भव छैन',
        headline: 'उपलब्ध जानकारीका आधारमा हामी यो पूर्वानुमानको भरपर्दो मूल्याङ्कन गर्न सक्दैनौं।',
        explanation:
          'आवश्यक जानकारी अपूर्ण छ वा यो जाँचको दायरा बाहिर छ। यसलाई कहिल्यै सुरक्षित वा कम जोखिम नठान्नुहोस्।',
        nextStep:
          'खेतको निर्णयका लागि यो जाँचमा भर नपर्नुहोस्। आधिकारिक IMD मौसम र बाढी चेतावनीको पालना गर्नुहोस्।',
      },
    },
    whyStatus: 'यो अवस्थाको कारण:',
    reasons: {
      NO_ELEVATED_SIGNAL: 'पूर्वानुमान संकेतहरू सामान्य सिन्थेटिक सीमाभित्र छन्।',
      ELEVATED_DISAGREEMENT: 'यस समय अवधिमा विभिन्न पूर्वानुमान सूचकहरूमा सामान्यभन्दा बढी भिन्नता छ।',
      INPUT_INCOMPLETE: 'जारी गर्ने समयमा केही आवश्यक पूर्वानुमान डेटा उपलब्ध थिएन।',
      OUT_OF_SUPPORTED_SCOPE: 'हालको अवस्था यो प्रोटोटाइप जाँचको दायरा बाहिर छ।',
    },
    windowTitle: 'जाँच गरिएको पूर्वानुमान अवधि',
    issuedLabel: 'जारी समय:',
    validUntilLabel: 'मान्य अवधि:',
    hoursAheadSuffix: 'घण्टा अगाडि',
    multiDayUnavailable:
      'बहु-दिने पूर्वानुमान अझै उपलब्ध छैन — यो API ले एक पटकमा एउटै अवधि जाँच गर्छ र मौसमको मात्रा दिँदैन।',
    importantLabel: 'महत्त्वपूर्ण:',
    reliabilityDifference:
      'पूर्वानुमान विश्वसनीयताले मौसम पूर्वानुमान कत्तिको भरपर्दो देखिन्छ भन्ने बताउँछ — वर्षा वा बाढी आउँछ कि आउँदैन भन्ने होइन।',
    imdPrefix: 'खराब मौसम वा बाढी सुरक्षाका लागि: सधैं आधिकारिक',
    imdName: 'भारत मौसम विज्ञान विभाग (IMD)',
    imdSuffix: 'को चेतावनी र स्थानीय प्रशासनको निर्देशन पालना गर्नुहोस्।',
    expertSummary: 'विशेषज्ञ विवरण (प्राविधिक अवस्था, कारण कोड र स्रोत)',
    errorTitle: 'पूर्वानुमान विश्वसनीयता सेवासँग जडान हुन सकेन।',
    errorHint: 'ब्याकएन्ड पोर्ट 8000 मा चलिरहेको छ कि छैन जाँच गर्नुहोस्, वा आधिकारिक IMD चेतावनी हेर्नुहोस्।',
    tryAgain: 'पुनः प्रयास गर्नुहोस्',
    emptyCases: 'अहिले ब्याकएन्ड सेवामा कुनै रिप्ले केस उपलब्ध छैन।',
    checkAgain: 'फेरि जाँच गर्नुहोस्',
  },
};

export function resolveInitialLanguage(): LanguageCode {
  if (typeof window !== 'undefined') {
    const raw = new URLSearchParams(window.location.search).get('lang')?.trim().toLowerCase();
    if (raw === 'en' || raw === 'hi' || raw === 'bn' || raw === 'ne') {
      return raw;
    }
  }
  return 'en';
}
