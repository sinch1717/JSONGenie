import { useState } from 'react';
import { Upload, FolderOpen, File, Trash2, Eye } from 'lucide-react';
import { uploadFile, getFiles, deleteFile } from '../services/api';

function FileManager({ onFileSelect }) {
  const [files, setFiles] = useState({
    inputs: [],
    targets: []
  });
  const [uploading, setUploading] = useState(false);
  const [selectedTab, setSelectedTab] = useState('inputs');

  const handleFileUpload = async (event, type) => {
    const file = event.target.files[0];
    if (!file) return;

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('type', type);

      await uploadFile(formData);
      
      // Refresh file list
      await loadFiles();
      
      // Show success notification
      alert(`File uploaded successfully to ${type}/`);
    } catch (error) {
      console.error('Upload error:', error);
      alert('Upload failed: ' + error.message);
    } finally {
      setUploading(false);
    }
  };

  const loadFiles = async () => {
    try {
      const [inputFiles, targetFiles] = await Promise.all([
        getFiles('inputs'),
        getFiles('targets')
      ]);
      
      setFiles({
        inputs: inputFiles,
        targets: targetFiles
      });
    } catch (error) {
      console.error('Error loading files:', error);
    }
  };

  const handleDelete = async (filename, type) => {
    if (!confirm(`Delete ${filename}?`)) return;

    try {
      await deleteFile(filename, type);
      await loadFiles();
    } catch (error) {
      console.error('Delete error:', error);
      alert('Delete failed: ' + error.message);
    }
  };

  const handleView = (file) => {
    if (onFileSelect) {
      onFileSelect(file);
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-lg border border-slate-200 p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-purple-100 rounded-lg">
            <FolderOpen className="w-6 h-6 text-purple-600" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-800">File Manager</h2>
            <p className="text-sm text-slate-600">Upload and manage JSON files</p>
          </div>
        </div>

        {/* Upload Buttons */}
        <div className="flex gap-2">
          <label className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg cursor-pointer hover:bg-blue-700 transition-colors">
            <Upload className="w-4 h-4" />
            <span className="text-sm font-medium">Upload Input</span>
            <input
              type="file"
              accept=".json"
              onChange={(e) => handleFileUpload(e, 'inputs')}
              className="hidden"
              disabled={uploading}
            />
          </label>

          <label className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg cursor-pointer hover:bg-green-700 transition-colors">
            <Upload className="w-4 h-4" />
            <span className="text-sm font-medium">Upload Target</span>
            <input
              type="file"
              accept=".json"
              onChange={(e) => handleFileUpload(e, 'targets')}
              className="hidden"
              disabled={uploading}
            />
          </label>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-200 mb-4">
        <button
          onClick={() => setSelectedTab('inputs')}
          className={`px-4 py-2 font-medium text-sm transition-colors ${
            selectedTab === 'inputs'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Input Files ({files.inputs.length})
        </button>
        <button
          onClick={() => setSelectedTab('targets')}
          className={`px-4 py-2 font-medium text-sm transition-colors ${
            selectedTab === 'targets'
              ? 'text-green-600 border-b-2 border-green-600'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Target Files ({files.targets.length})
        </button>
      </div>

      {/* File List */}
      <div className="space-y-2">
        {files[selectedTab].length === 0 ? (
          <div className="text-center py-12">
            <File className="w-12 h-12 text-slate-300 mx-auto mb-3" />
            <p className="text-sm text-slate-500">No files uploaded yet</p>
            <p className="text-xs text-slate-400 mt-1">
              Upload JSON files to get started
            </p>
          </div>
        ) : (
          files[selectedTab].map((file, index) => (
            <div
              key={index}
              className="flex items-center justify-between p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors"
            >
              <div className="flex items-center gap-3 flex-1 min-w-0">
                <File className="w-5 h-5 text-slate-400 flex-shrink-0" />
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium text-slate-800 truncate">
                    {file.name}
                  </p>
                  <p className="text-xs text-slate-500">
                    {file.size} • {file.modified}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => handleView(file)}
                  className="p-2 text-blue-600 hover:bg-blue-50 rounded transition-colors"
                  title="View file"
                >
                  <Eye className="w-4 h-4" />
                </button>
                <button
                  onClick={() => handleDelete(file.name, selectedTab)}
                  className="p-2 text-red-600 hover:bg-red-50 rounded transition-colors"
                  title="Delete file"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Info Box */}
      <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <p className="text-sm text-blue-800">
          <strong>💡 Pro Tip:</strong> When you upload or modify a target file, 
          the agent automatically detects it and generates/updates the JOLT specification.
        </p>
      </div>
    </div>
  );
}

export default FileManager;