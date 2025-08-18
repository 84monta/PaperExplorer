import React, { useState, useEffect } from 'react';
import { X, Save, Loader2 } from 'lucide-react';
import { apiClient, isErrorResponse, isConfigResponse } from '../services/api';
import { AppConfig } from '../services/types';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSave?: (config: AppConfig) => void;
}

const ARXIV_CATEGORIES = {
  "Computer Science": [
    "cs.AI", "cs.LG", "cs.CL", "cs.CV", "cs.RO", "cs.NE", "cs.IR", "cs.IT"
  ],
  "Physics": [
    "physics.optics", "physics.flu-dyn", "physics.plasm-ph", "physics.data-an", "physics.comp-ph"
  ],
  "Mathematics": [
    "math.AP", "math.CO", "math.DS", "math.NA", "math.PR", "math.ST"
  ],
  "Quantitative Biology": [
    "q-bio.BM", "q-bio.GN", "q-bio.MN", "q-bio.NC", "q-bio.PE"
  ],
  "Quantum Physics": [
    "quant-ph"
  ]
};

const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose, onSave }) => {
  const [config, setConfig] = useState<AppConfig | null>(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState<'auto-download' | 'llm' | 'translation' | 'journals'>('auto-download');

  useEffect(() => {
    if (isOpen) {
      loadConfig();
    }
  }, [isOpen]);

  const loadConfig = async () => {
    setLoading(true);
    try {
      const response = await apiClient.getConfig();
      if (isErrorResponse(response)) {
        console.error('設定の読み込みに失敗しました:', response.message);
        setConfig(getDefaultConfig());
      } else if (isConfigResponse(response)) {
        setConfig(response.config);
      } else {
        console.error('予期しないレスポンス形式:', response);
        setConfig(getDefaultConfig());
      }
    } catch (error) {
      console.error('設定の読み込み中にエラーが発生しました:', error);
      setConfig(getDefaultConfig());
    } finally {
      setLoading(false);
    }
  };

  const getDefaultConfig = (): AppConfig => ({
    auto_download: {
      enabled: false,
      categories: [],
      journals: [],
      days_back: 3,
    },
    llm: {
      provider: 'lm_studio',
      base_url: 'http://localhost:1234',
      model: '',
      api_key: '',
      timeout: 30,
      max_tokens: 2000,
    },
    translation: {
      enabled: false,
      provider: 'google',
      api_key: '',
      target_language: 'ja',
    },
    journals: {},
  });

  const updateConfig = (path: string, value: any) => {
    if (!config) return;
    
    const keys = path.split('.');
    const newConfig = { ...config };
    let current: any = newConfig;
    
    for (let i = 0; i < keys.length - 1; i++) {
      current = current[keys[i]];
    }
    current[keys[keys.length - 1]] = value;
    
    setConfig(newConfig);
  };

  const handleCategoryChange = (category: string) => {
    if (!config) return;

    const currentCategories = config.auto_download.categories || [];
    const newCategories = currentCategories.includes(category)
      ? currentCategories.filter((c) => c !== category)
      : [...currentCategories, category];
    
    updateConfig('auto_download.categories', newCategories);
  };

  const handleSave = async () => {
    if (!config) return;

    setSaving(true);
    try {
      const response = await apiClient.updateConfig({ config });
      if (isErrorResponse(response)) {
        console.error('設定の保存に失敗しました:', response.message);
        alert('設定の保存に失敗しました: ' + response.message);
      } else if (isConfigResponse(response)) {
        onSave?.(response.config);
        onClose();
      } else {
        console.error('予期しないレスポンス形式:', response);
        alert('設定の保存に失敗しました: 予期しないレスポンス形式');
      }
    } catch (error) {
      console.error('設定の保存中にエラーが発生しました:', error);
      alert('設定の保存中にエラーが発生しました');
    } finally {
      setSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-4xl max-h-[90vh] overflow-hidden">
        {/* ヘッダー */}
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <h2 className="text-xl font-semibold text-gray-900">設定</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {loading ? (
          <div className="flex items-center justify-center p-8">
            <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
            <span className="ml-2 text-gray-600">設定を読み込み中...</span>
          </div>
        ) : (
          <>
            {/* タブナビゲーション */}
            <div className="flex border-b border-gray-200">
              <button
                onClick={() => setActiveTab('auto-download')}
                className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === 'auto-download'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                自動ダウンロード
              </button>
              <button
                onClick={() => setActiveTab('llm')}
                className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === 'llm'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                LLM設定
              </button>
              <button
                onClick={() => setActiveTab('translation')}
                className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === 'translation'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                翻訳設定
              </button>
              <button
                onClick={() => setActiveTab('journals')}
                className={`px-6 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === 'journals'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                ジャーナル認証
              </button>
            </div>

            {/* タブコンテンツ */}
            <div className="p-6 max-h-[60vh] overflow-y-auto">
              {config ? (
                <>
                  {/* 自動ダウンロード設定 */}
                  {activeTab === 'auto-download' && (
                    <div className="space-y-6">
                      <div>
                        <label className="flex items-center space-x-2">
                          <input
                            type="checkbox"
                            checked={config.auto_download.enabled}
                            onChange={(e) => updateConfig('auto_download.enabled', e.target.checked)}
                            className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                          />
                          <span className="text-sm font-medium text-gray-700">自動ダウンロードを有効にする</span>
                        </label>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                          ダウンロード対象期間（日数）
                        </label>
                        <input
                          type="number"
                          min="1"
                          max="30"
                          value={config.auto_download.days_back}
                          onChange={(e) => updateConfig('auto_download.days_back', parseInt(e.target.value) || 3)}
                          className="w-24 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                        <span className="ml-2 text-sm text-gray-500">日以内の論文をダウンロード</span>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                          ダウンロード対象のarXivカテゴリ
                        </label>
                        <div className="space-y-4">
                          {Object.entries(ARXIV_CATEGORIES).map(([group, categories]) => (
                            <div key={group}>
                              <h4 className="text-sm font-semibold text-gray-800 mb-2">{group}</h4>
                              <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                                {categories.map((cat) => (
                                  <label key={cat} className="flex items-center space-x-2">
                                    <input
                                      type="checkbox"
                                      checked={config.auto_download.categories.includes(cat)}
                                      onChange={() => handleCategoryChange(cat)}
                                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                    />
                                    <span className="text-sm text-gray-600">{cat}</span>
                                  </label>
                                ))}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* LLM設定 */}
                  {activeTab === 'llm' && (
                    <div className="space-y-6">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                          プロバイダー
                        </label>
                        <select
                          value={config.llm.provider}
                          onChange={(e) => updateConfig('llm.provider', e.target.value)}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        >
                          <option value="lm_studio">LM Studio</option>
                          <option value="openai">OpenAI</option>
                        </select>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                          ベースURL
                        </label>
                        <input
                          type="url"
                          value={config.llm.base_url}
                          onChange={(e) => updateConfig('llm.base_url', e.target.value)}
                          placeholder="http://localhost:1234"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                          モデル名
                        </label>
                        <input
                          type="text"
                          value={config.llm.model}
                          onChange={(e) => updateConfig('llm.model', e.target.value)}
                          placeholder="例: llama-2-7b-chat"
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                      </div>
                    </div>
                  )}

                  {/* 翻訳設定 */}
                  {activeTab === 'translation' && (
                    <div className="space-y-6">
                      <div>
                        <label className="flex items-center space-x-2">
                          <input
                            type="checkbox"
                            checked={config.translation.enabled}
                            onChange={(e) => updateConfig('translation.enabled', e.target.checked)}
                            className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                          />
                          <span className="text-sm font-medium text-gray-700">翻訳機能を有効にする</span>
                        </label>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                          翻訳プロバイダー
                        </label>
                        <select
                          value={config.translation.provider}
                          onChange={(e) => updateConfig('translation.provider', e.target.value)}
                          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                        >
                          <option value="google">Google Translate</option>
                          <option value="lm_studio">LM Studio</option>
                          <option value="deepl">DeepL</option>
                          <option value="azure">Azure Translator</option>
                        </select>
                      </div>
                    </div>
                  )}

                  {/* ジャーナル認証設定 */}
                  {activeTab === 'journals' && (
                    <div className="space-y-6">
                      <p className="text-sm text-gray-600">
                        各ジャーナルの認証情報を設定してください。認証情報は暗号化されて保存されます。
                      </p>
                      <div className="text-center py-8 text-gray-500">
                        ジャーナル認証機能は開発中です
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  設定データを読み込めませんでした
                </div>
              )}
            </div>

            {/* フッター */}
            <div className="flex items-center justify-end space-x-3 p-6 border-t border-gray-200">
              <button
                onClick={onClose}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                キャンセル
              </button>
              <button
                onClick={handleSave}
                disabled={saving}
                className="inline-flex items-center px-4 py-2 text-sm font-medium text-white bg-blue-600 border border-transparent rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {saving ? (
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Save className="w-4 h-4 mr-2" />
                )}
                保存
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default SettingsModal;
