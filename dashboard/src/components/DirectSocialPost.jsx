import React, { useState, useEffect } from 'react';
import {
  Instagram, Youtube, Plus, X, CheckCircle, AlertCircle,
  Loader2, Share2, Settings, LogOut, RefreshCw
} from 'lucide-react';
import { apiFetch, apiJson, QuotaError, openQuotaWall } from '../lib/api';
import { track } from '../lib/analytics';

const PLATFORM_INFO = {
  instagram: {
    icon: Instagram,
    label: 'Instagram',
    color: 'from-pink-500 via-red-500 to-orange-500',
    description: 'Post Reels directly',
  },
  youtube: {
    icon: Youtube,
    label: 'YouTube',
    color: 'from-red-600 to-red-400',
    description: 'Post Shorts directly',
  },
};

export default function DirectSocialPost({
  jobId,
  clipIndex,
  clip,
  onClose,
  isManaged
}) {
  const [accounts, setAccounts] = useState({});
  const [loading, setLoading] = useState(false);
  const [connecting, setConnecting] = useState(null);
  const [posting, setPosting] = useState({});
  const [postResult, setPostResult] = useState(null);
  const [showConnectModal, setShowConnectModal] = useState(null);
  const [formData, setFormData] = useState({
    title: clip?.video_title_for_youtube_short || 'Viral Short',
    description: clip?.video_description_for_instagram || clip?.video_description_for_tiktok || '',
    tags: '',
    platforms: {},
  });
  const [scheduleDate, setScheduleDate] = useState(null);
  const [isScheduling, setIsScheduling] = useState(false);

  // Load connected accounts
  const loadAccounts = async () => {
    try {
      const res = await apiFetch('/api/social/direct/accounts');
      if (res.ok) {
        const data = await res.json();
        const accountMap = {};
        data.accounts?.forEach(acc => {
          accountMap[acc.platform] = acc;
        });
        setAccounts(accountMap);

        // Auto-select connected platforms
        const newPlatforms = {};
        Object.keys(accountMap).forEach(p => newPlatforms[p] = true);
        setFormData(prev => ({ ...prev, platforms: newPlatforms }));
      }
    } catch (e) {
      console.error('Failed to load accounts:', e);
    }
  };

  useEffect(() => {
    loadAccounts();
  }, []);

  // Handle OAuth connection
  const handleConnect = async (platform) => {
    setConnecting(platform);
    try {
      const res = await apiFetch(`/api/social/direct/connect/${platform}`, {
        method: 'GET',
      });
      if (res.ok) {
        const data = await res.json();
        // Open OAuth in popup
        const popup = window.open(data.auth_url, 'oauth', 'width=600,height=700');

        // Poll for completion
        const checkClosed = setInterval(() => {
          if (popup.closed) {
            clearInterval(checkClosed);
            setConnecting(null);
            setTimeout(loadAccounts, 1000); // Reload after popup closes
          }
        }, 500);
      }
    } catch (e) {
      console.error('Connect failed:', e);
      setConnecting(null);
    }
  };

  // Handle disconnect
  const handleDisconnect = async (platform) => {
    if (!window.confirm(`Disconnect ${PLATFORM_INFO[platform]?.label || platform}?`)) return;

    try {
      const res = await apiFetch(`/api/social/direct/accounts/${platform}`, {
        method: 'DELETE',
      });
      if (res.ok) {
        setAccounts(prev => {
          const next = { ...prev };
          delete next[platform];
          return next;
        });
        setFormData(prev => {
          const next = { ...prev, platforms: { ...prev.platforms, [platform]: false } };
          return next;
        });
      }
    } catch (e) {
      console.error('Disconnect failed:', e);
    }
  };

  // Handle posting
  const handlePost = async () => {
    const selectedPlatforms = Object.keys(formData.platforms).filter(p => formData.platforms[p]);

    if (selectedPlatforms.length === 0) {
      setPostResult({ success: false, msg: 'Select at least one platform.' });
      return;
    }

    // Check all selected platforms are connected
    const notConnected = selectedPlatforms.filter(p => !accounts[p]);
    if (notConnected.length > 0) {
      setPostResult({
        success: false,
        msg: `Connect ${notConnected.map(p => PLATFORM_INFO[p].label).join(', ')} first.`
      });
      return;
    }

    if (isScheduling && !scheduleDate) {
      setPostResult({ success: false, msg: 'Please select a date and time.' });
      return;
    }

    setPosting(prev => ({ ...prev, [selectedPlatforms.join(',')]: true }));
    setPostResult({ success: null, msg: 'Posting...' });

    try {
      const payload = {
        job_id: jobId,
        clip_index: clipIndex,
        platforms: selectedPlatforms,
        title: formData.title,
        description: formData.description,
        tags: formData.tags.split(',').map(t => t.trim()).filter(Boolean),
      };

      if (isScheduling && scheduleDate) {
        payload.scheduled_date = new Date(scheduleDate).toISOString();
        payload.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
      }

      const res = await apiFetch('/api/social/direct/post', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errText = await res.text();
        let detail = errText;
        try { detail = JSON.parse(errText).detail || errText; } catch { }
        throw new Error(detail);
      }

      const result = await res.json();

      if (result.success) {
        setPostResult({
          success: true,
          msg: `Posted to ${result.posted_to.map(p => PLATFORM_INFO[p].label).join(', ')}!`
        });
        track('DirectSocialPostSuccess', {
          props: { platforms: result.posted_to.join(','), job_id: jobId }
        });
        setTimeout(() => {
          setPostResult(null);
          onClose?.();
        }, 3000);
      } else {
        const failed = Object.keys(result.errors || {});
        setPostResult({
          success: false,
          msg: failed.length
            ? `Failed on ${failed.map(p => PLATFORM_INFO[p].label).join(', ')}: ${Object.values(result.errors).join('; ')}`
            : 'Post failed'
        });
        track('DirectSocialPostFailed', {
          props: { platforms: selectedPlatforms.join(','), errors: JSON.stringify(result.errors) }
        });
      }

    } catch (e) {
      if (e instanceof QuotaError) {
        openQuotaWall(e, 'social_post');
        return;
      }
      setPostResult({ success: false, msg: `Failed: ${e.message}` });
    } finally {
      setPosting({});
    }
  };

  const connectedPlatforms = Object.keys(accounts);
  const availablePlatforms = Object.keys(PLATFORM_INFO);

  return (
    <div className="card p-4 sm:p-6 animate-fade max-w-2xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-lg font-semibold">Post to Socials</h2>
        <button
          onClick={onClose}
          className="p-1 text-muted hover:text-ink hover:bg-paper3 rounded-full transition-colors"
          aria-label="Close"
        >
          <X size={20} />
        </button>
      </div>

      {/* Connected Accounts */}
      <div className="mb-6">
        <p className="eyebrow mb-3">Connected Accounts</p>
        <div className="grid gap-3 sm:grid-cols-2">
          {availablePlatforms.map(platform => {
            const info = PLATFORM_INFO[platform];
            const account = accounts[platform];
            const Icon = info.icon;
            const isConnecting = connecting === platform;

            return (
              <div
                key={platform}
                className={`relative p-4 rounded-input border transition-colors ${
                  account
                    ? 'border-emerald-500/30 bg-emerald-500/5'
                    : 'border-rule2 hover:border-accent/50'
                }`}
              >
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-lg bg-gradient-to-br ${info.color} text-white`}>
                    <Icon size={20} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-ink truncate">{info.label}</p>
                    <p className="text-xs text-muted">{info.description}</p>
                    {account && (
                      <p className="text-xs text-emerald-600 mt-1 flex items-center gap-1">
                        <CheckCircle size={12} /> Connected as {account.account_name}
                      </p>
                    )}
                  </div>
                </div>

                {!account ? (
                  <button
                    onClick={() => handleConnect(platform)}
                    disabled={isConnecting}
                    className="absolute inset-0 btn-primary opacity-0 hover:opacity-100 transition-opacity text-sm py-2"
                  >
                    {isConnecting ? (
                      <span className="flex items-center justify-center gap-2">
                        <Loader2 size={14} className="animate-spin" />
                        Connecting...
                      </span>
                    ) : (
                      <span className="flex items-center justify-center gap-2">
                        <Plus size={14} />
                        Connect
                      </span>
                    )}
                  </button>
                ) : (
                  <button
                    onClick={() => handleDisconnect(platform)}
                    className="absolute top-2 right-2 p-1 text-muted hover:text-danger hover:bg-danger/10 rounded-full transition-colors opacity-0 group-hover:opacity-100"
                    aria-label={`Disconnect ${info.label}`}
                  >
                    <LogOut size={16} />
                  </button>
                )}
              </div>
            );
          })}
        </div>

        {connectedPlatforms.length === 0 && (
          <p className="text-center text-muted text-sm mt-4">
            Connect Instagram and/or YouTube to post your clips directly.
            No middleman, no monthly limits — uses your own API access.
          </p>
        )}
      </div>

      {/* Post Form - only show if at least one platform connected */}
      {connectedPlatforms.length > 0 && (
        <div className="border-t border-rule pt-6">
          <p className="eyebrow mb-4">New Post</p>

          <div className="space-y-4">
            {/* Platform Selection */}
            <div>
              <p className="text-sm font-medium mb-2">Platforms</p>
              <div className="flex flex-wrap gap-2">
                {connectedPlatforms.map(platform => {
                  const info = PLATFORM_INFO[platform];
                  const Icon = info.icon;
                  const checked = formData.platforms[platform];

                  return (
                    <label key={platform} className="cursor-pointer">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={e => setFormData(prev => ({
                          ...prev,
                          platforms: { ...prev.platforms, [platform]: e.target.checked }
                        }))}
                        className="sr-only peer"
                      />
                      <div className={`flex items-center gap-2 px-3 py-2 rounded-input border transition-colors ${
                        checked
                          ? 'border-accent bg-accent/5 text-ink'
                          : 'border-rule2 text-muted hover:border-accent/50'
                      }`}>
                        <Icon size={16} className={checked ? 'text-accent' : ''} />
                        <span className="text-sm">{info.label}</span>
                      </div>
                    </label>
                  );
                })}
              </div>
            </div>

            {/* Title */}
            <div>
              <label className="eyebrow block mb-1">Title</label>
              <input
                type="text"
                value={formData.title}
                onChange={e => setFormData(prev => ({ ...prev, title: e.target.value }))}
                placeholder="Clip title..."
                className="input-field"
                maxLength={100}
              />
              <p className="text-xs text-muted mt-1">{formData.title.length}/100</p>
            </div>

            {/* Description */}
            <div>
              <label className="eyebrow block mb-1">Description</label>
              <textarea
                value={formData.description}
                onChange={e => setFormData(prev => ({ ...prev, description: e.target.value }))}
                placeholder="Add a description..."
                className="input-field min-h-[80px] resize-y"
                rows={3}
              />
            </div>

            {/* Tags */}
            <div>
              <label className="eyebrow block mb-1">Tags (comma separated)</label>
              <input
                type="text"
                value={formData.tags}
                onChange={e => setFormData(prev => ({ ...prev, tags: e.target.value }))}
                placeholder="viral, funny, gaming, shorts"
                className="input-field"
              />
            </div>

            {/* Schedule Option */}
            <div>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={isScheduling}
                  onChange={e => setIsScheduling(e.target.checked)}
                  className="w-4 h-4 accent-accent"
                />
                <span className="text-sm text-ink2">Schedule for later</span>
              </label>
              {isScheduling && (
                <input
                  type="datetime-local"
                  value={scheduleDate}
                  onChange={e => setScheduleDate(e.target.value)}
                  className="input-field mt-2 max-w-xs"
                  min={new Date(Date.now() - 60000).toISOString().slice(0, 16)}
                />
              )}
            </div>

            {/* Post Button */}
            <button
              onClick={handlePost}
              disabled={Object.values(posting).some(v => v)}
              className="w-full btn-primary py-3 text-lg"
            >
              {Object.values(posting).some(v => v) ? (
                <>
                  <Loader2 size={20} className="animate-spin mr-2" />
                  Posting...
                </>
              ) : (
                'Post to Selected Platforms'
              )}
            </button>
          </div>

          {/* Result Message */}
          {postResult && (
            <div className={`mt-4 p-3 rounded-input text-sm flex items-center gap-2 ${
              postResult.success === true
                ? 'bg-emerald-500/10 text-emerald-600 border border-emerald-500/30'
                : postResult.success === false
                ? 'bg-danger/10 text-danger border border-danger/30'
                : 'bg-brass/10 text-brass border border-brass/30'
            }`}>
              {postResult.success === true && <CheckCircle size={18} />}
              {postResult.success === false && <AlertCircle size={18} />}
              {postResult.success === null && <Loader2 size={18} className="animate-spin" />}
              <span>{postResult.msg}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}