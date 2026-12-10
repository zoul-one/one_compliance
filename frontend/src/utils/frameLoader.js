// ============================================================
// FRAME LOADER
// Skeleton overlay for iframe popups. Sits over the (invisible)
// iframe while the native form loads, then fades out.
// ============================================================

function ensureLoaderStyle() {
    if (document.getElementById('frame-loader-style')) return
    const style = document.createElement('style')
    style.id = 'frame-loader-style'
    style.textContent = `
        .frame-loader-host { position: relative; }
        .frame-loader {
            position: absolute;
            inset: 0;
            z-index: 2;
            box-sizing: border-box;
            padding: 20px 24px;
            overflow: hidden;
            background: var(--modal-bg, var(--card-bg, #fff));
            transition: opacity 0.2s ease;
        }
        .frame-loader.is-hiding { opacity: 0; pointer-events: none; }

        .frame-loader .sk {
            background: linear-gradient(
                90deg,
                var(--gray-100, #f4f5f6) 25%,
                var(--gray-200, #ebeef0) 37%,
                var(--gray-100, #f4f5f6) 63%
            );
            background-size: 400% 100%;
            animation: frame-loader-shimmer 1.4s ease infinite;
            border-radius: var(--border-radius, 6px);
        }
        .frame-loader .sk-circle { border-radius: 50%; flex-shrink: 0; }
        .frame-loader .sk-row { display: flex; align-items: center; gap: 12px; }
        .frame-loader .sk-stack { display: flex; flex-direction: column; gap: 8px; flex: 1; }
        .frame-loader .sk-card {
            flex: 1;
            padding: 12px 14px;
            border: 1px solid var(--border-color, #ededed);
            border-radius: var(--border-radius-md, 8px);
        }
        .frame-loader .sk-table {
            border: 1px solid var(--border-color, #ededed);
            border-radius: var(--border-radius-md, 8px);
            overflow: hidden;
        }
        .frame-loader .sk-table-row {
            height: 40px;
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 0 12px;
            border-top: 1px solid var(--border-color, #ededed);
        }
        .frame-loader .sk-table-row:first-child {
            border-top: 0;
            background: var(--subtle-fg, #f8f8f8);
        }

        @keyframes frame-loader-shimmer {
            0%   { background-position: 100% 50%; }
            100% { background-position: 0 50%; }
        }
    `
    document.head.appendChild(style)
}

const MARKUP = {
    // Comments box + Activity timeline
    comments: `
        <div class="sk sk-row" style="background:none;animation:none">
            <div class="sk sk-circle" style="width:32px;height:32px"></div>
            <div class="sk" style="flex:1;height:34px"></div>
        </div>
        <div class="sk" style="width:80px;height:14px;margin:28px 0 18px"></div>
        ${[0, 1, 2].map(() => `
            <div class="sk-row" style="margin-bottom:14px;align-items:flex-start">
                <div class="sk sk-circle" style="width:28px;height:28px;margin-top:10px"></div>
                <div class="sk-card">
                    <div class="sk-stack">
                        <div class="sk" style="width:38%;height:12px"></div>
                        <div class="sk" style="width:72%;height:12px"></div>
                    </div>
                </div>
            </div>
        `).join('')}
    `,

    // Time logs table + Total Working Hours
    timesheet: `
        <div class="sk" style="width:90px;height:12px;margin-bottom:10px"></div>
        <div class="sk-table">
            ${[0, 1, 2, 3].map(() => `
                <div class="sk-table-row">
                    <div class="sk" style="width:16px;height:14px"></div>
                    <div class="sk" style="flex:1.2;height:12px"></div>
                    <div class="sk" style="flex:1;height:12px"></div>
                    <div class="sk" style="flex:1;height:12px"></div>
                    <div class="sk" style="flex:0.8;height:12px"></div>
                </div>
            `).join('')}
        </div>
        <div class="sk" style="width:70px;height:28px;margin-top:10px"></div>
        <div class="sk" style="width:130px;height:12px;margin-top:22px"></div>
        <div class="sk" style="width:45%;height:32px;margin-top:8px"></div>
    `,
}

/**
 * Cover an iframe with a skeleton until reveal() is called.
 * @param {HTMLElement} host   element that contains the iframe
 * @param {HTMLIFrameElement} iframe
 * @param {'comments'|'timesheet'} variant
 * @returns {{ reveal: () => void }}
 */
export function attachFrameLoader(host, iframe, variant) {
    ensureLoaderStyle()

    host.classList.add('frame-loader-host')
    iframe.style.opacity = '0'

    const loader = document.createElement('div')
    loader.className = 'frame-loader'
    loader.setAttribute('aria-busy', 'true')
    loader.setAttribute('aria-label', 'Loading')
    loader.innerHTML = MARKUP[variant] || ''
    host.appendChild(loader)

    let revealed = false
    const reveal = () => {
        if (revealed) return
        revealed = true
        clearTimeout(fallback)
        iframe.style.opacity = '1'
        loader.classList.add('is-hiding')
        setTimeout(() => loader.remove(), 220)
    }

    // Safety net: never leave the skeleton up forever
    const fallback = setTimeout(reveal, 12000)

    return { reveal }
}