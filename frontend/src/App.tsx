/** Rute aplikasi. */

import { Navigate, Route, Routes } from 'react-router-dom';

import { Layout } from './components/Layout';
import { ProjectLayout } from './components/ProjectLayout';
import Agents from './pages/Agents';
import AnimationStudio from './pages/AnimationStudio';
import ApiManager from './pages/ApiManager';
import AudioStudio from './pages/AudioStudio';
import CharacterStudio from './pages/CharacterStudio';
import Dashboard from './pages/Dashboard';
import ImageStudio from './pages/ImageStudio';
import ModelLibrary from './pages/ModelLibrary';
import Projects from './pages/Projects';
import SettingsPage from './pages/Settings';
import StoryStudio from './pages/StoryStudio';
import StoryboardStudio from './pages/StoryboardStudio';
import VideoEditor from './pages/VideoEditor';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="projects" element={<Projects />} />
        <Route path="p/:id" element={<ProjectLayout />}>
          <Route index element={<Navigate to="story" replace />} />
          <Route path="story" element={<StoryStudio />} />
          <Route path="characters" element={<CharacterStudio />} />
          <Route path="storyboard" element={<StoryboardStudio />} />
          <Route path="images" element={<ImageStudio />} />
          <Route path="animation" element={<AnimationStudio />} />
          <Route path="audio" element={<AudioStudio />} />
          <Route path="editor" element={<VideoEditor />} />
          <Route path="agents" element={<Agents />} />
        </Route>
        <Route path="models" element={<ModelLibrary />} />
        <Route path="api-manager" element={<ApiManager />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
