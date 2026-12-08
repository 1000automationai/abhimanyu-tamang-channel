import {loadFont} from '@remotion/google-fonts/Inter';

const {fontFamily} = loadFont('normal', {weights: ['400', '600', '800'], subsets: ['latin']});

export const theme = {
  font: fontFamily,
  bg: '#0A0B10',
  bg2: '#11131B',
  panel: '#161925',
  line: '#262A3A',
  text: '#F4F6FA',
  muted: '#8B91A5',
  accent: '#7CFFB2', // the one accent colour
};
