import React from 'react';
import {Composition} from 'remotion';
import {Main, Reel, Thumb} from './Videos';

const sample = {
  fps: 30,
  totalFrames: 150,
  channel: 'Abhimanyu Tamang',
  handle: '@AbhimanyuTamangAI',
  disclosure: 'Presented by an AI version of Abhimanyu Tamang',
  chapters: [{name: 'Intro', start: 0, end: 150}],
  scenes: [],
  presenter: null,
};

const fromProps = ({props}: {props: any}) => ({durationInFrames: Math.max(30, props.totalFrames || 30)});

export const Root: React.FC = () => (
  <>
    <Composition id="Main" component={Main as any} width={1920} height={1080} fps={30} durationInFrames={150}
      defaultProps={sample as any} calculateMetadata={fromProps as any} />
    <Composition id="Reel" component={Reel as any} width={1080} height={1920} fps={30} durationInFrames={150}
      defaultProps={sample as any} calculateMetadata={fromProps as any} />
    <Composition id="Thumb" component={Thumb as any} width={1280} height={720} fps={30} durationInFrames={1}
      defaultProps={{text: 'FREE AI TOOLS', title: '', channel: 'Abhimanyu Tamang'} as any} />
  </>
);
