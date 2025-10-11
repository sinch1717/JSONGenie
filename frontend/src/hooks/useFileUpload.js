import { useState } from 'react';
import api from '../services/api';

export const useFileUpload = () => {
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState(null);

  const validateJSON = (content) => {
    try {
      JSON.parse(content);
      return true;
    } catch (e) {
      return false;
    }
  };

  const uploadFile = async (file, type) => {
    if (!file) {
      throw new Error('No file provided');
    }

    if (!file.name.endsWith('.json')) {
      throw new Error('Only JSON files are supported');
    }

    setIsUploading(true);
    setError(null);
    setUploadProgress(0);

    try {
      const text = await file.text();
      
      if (!validateJSON(text)) {
        throw new Error('Invalid JSON format');
      }

      const content = JSON.parse(text);
      
      setUploadProgress(50);

      const result = await api.uploadFile({
        filename: file.name,
        content: content,
        type: type
      });

      setUploadProgress(100);
      
      return {
        ...result,
        content: content
      };
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsUploading(false);
      setTimeout(() => setUploadProgress(0), 1000);
    }
  };

  return {
    uploadFile,
    isUploading,
    uploadProgress,
    error
  };
};