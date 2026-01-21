
/*
script.js
Handles:
- Upload form and interactions (AJAX to /generate)
- Chat interactions (AJAX to /chat)
- Sidebar toggle and history loading (server + localStorage)
- Rendering summary (HTML), Q&A, flashcards (with flip), chat messages
- Persists chat history to localStorage for persistence
*/

$(function () {
  const $menuBtn = $('#menuBtn');
  const $sidebar = $('#sidebar');
  const $mainContent = $('#mainContent');
  const $uploadForm = $('#uploadForm');
  const $outputType = $('#outputType');
  const $qaCountWrap = $('#qaCountWrap');
  const $numQuestions = $('#numQuestions');
  const $result = $('#result');
  const $chatContainer = $('#chatContainer');
  const $chatInput = $('#chatInput');
  const $sendBtn = $('#sendBtn');
  const HISTORY_KEY = 'studybot_history_local';

  // Toggle sidebar
  $menuBtn.on('click', () => {
    $sidebar.toggleClass('active');
    // shrink main content area when sidebar open
    if ($sidebar.hasClass('active')) $mainContent.addClass('shift'); else $mainContent.removeClass('shift');
    loadHistory(); // refresh history
  });

  // Show number input when Q&A is selected
  $outputType.on('change', () => {
    if ($outputType.val() === 'Q&A') $qaCountWrap.removeClass('d-none'); else $qaCountWrap.addClass('d-none');
  });

  // Load history from server + localStorage
  function loadHistory() {
    // clear list
    $('#historyList').empty();
    // load server history
    $.get('/history').done((serverHistory) => {
      // prepend server history
      serverHistory.slice().reverse().forEach(item => {
        let html = '';
        if (item.type === 'action') {
          html = `<div style="padding:8px;border-bottom:1px solid #f3f7ff"><b>${item.action}</b> — ${item.difficulty}</div>`;
        } else if (item.type === 'qa') {
          html = `<div style="padding:8px;border-bottom:1px solid #f3f7ff"><small><b>Q:</b> ${escapeHtml(item.question)}</small><br><small class="text-muted">${escapeHtml(item.answer)}</small></div>`;
        }
        $('#historyList').append(html);
      });

      // also load local storage extras (persisted chat)
      const local = JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
      local.slice().reverse().forEach(it => {
        const html = `<div style="padding:8px;border-bottom:1px solid #f3f7ff"><small>${escapeHtml(it)}</small></div>`;
        $('#historyList').append(html);
      });
    }).fail(() => {
      // fallback to local only
      const local = JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
      local.slice().reverse().forEach(it => {
        const html = `<div style="padding:8px;border-bottom:1px solid #f3f7ff"><small>${escapeHtml(it)}</small></div>`;
        $('#historyList').append(html);
      });
    });
  }

  // Escape HTML (basic)
  function escapeHtml(s) {
    if (!s) return '';
    return $('<div>').text(s).html();
  }

  // Append chat message
  function appendChat(sender, text) {
    const cls = sender === 'user' ? 'user-message' : 'bot-message';
    const el = $(`<div class="chat-message ${cls}"></div>`).html(text);
    $chatContainer.append(el);
    $chatContainer.scrollTop($chatContainer[0].scrollHeight);
  }

  // Persist short record to localStorage history for sidebar
  function persistLocalHistory(text) {
    let arr = JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]');
    arr.push(text);
    if (arr.length > 120) arr = arr.slice(arr.length - 120); // keep recent 120
    localStorage.setItem(HISTORY_KEY, JSON.stringify(arr));
  }

  // Form submit -> generate endpoint
  $uploadForm.on('submit', function (e) {
    e.preventDefault();
    const fileInput = $('#fileInput')[0];
    if (!fileInput.files || fileInput.files.length === 0) {
      alert('Please choose a file to upload.');
      return;
    }

    const fd = new FormData();
    fd.append('file', fileInput.files[0]);
    fd.append('outputType', $outputType.val());
    fd.append('difficulty', $('#difficulty').val());
    if ($outputType.val() === 'Q&A') fd.append('numQuestions', $numQuestions.val());

    // Show loading spinner
    $result.html('<div class="text-center"><div class="spinner-border text-primary" role="status"><span class="sr-only">Loading...</span></div><p class="text-muted mt-2">Generating, please wait…</p></div>');
    $.ajax({
      url: '/generate',
      type: 'POST',
      data: fd,
      contentType: false,
      processData: false,
      success: function (resp) {
        renderResult(resp);
        // server history updated; refresh sidebar & persist to local cache
        loadHistory();
        persistLocalHistory(`Generated: ${$outputType.val()} (${$('#difficulty').val()})`);
      },
      error: function (xhr) {
        const msg = xhr.responseJSON?.error || 'Upload failed';
        $result.html(`<div class="text-danger">${escapeHtml(msg)}</div>`);
      }
    });
  });

  // Render results (summary, qa, flashcards)
  function renderResult(data) {
    let html = '';
    if (data.summary) {
      html += `<div class="mb-3"><h4 class="section-title"> Summary</h4>${data.summary}</div>`;
    }
    if (data.qa) {
      html += `<div class="mb-3"><h4 class="section-title"> Q&A</h4>`;
      data.qa.forEach((item, idx) => {
        html += `<div class="card mb-2">
                   <div class="card-header">
                     <b>${escapeHtml(item.question)}</b>
                   </div>
                   <div class="card-body">
                     <div class="options" data-qa-idx="${idx}">`;
        item.options.forEach((opt, optIdx) => {
          html += `<button class="btn btn-outline-primary me-2 mb-2 option-btn" data-opt-idx="${optIdx}">${escapeHtml(opt)}</button>`;
        });
        html += `</div>
                     <div class="feedback mt-2" id="feedback-${idx}" style="display:none;"></div>
                   </div>
                 </div>`;
      });
      html += `</div>`;
    }
    if (data.flashcards) {
      html += `<div><h4 class="section-title">🃏 Flashcards</h4>
               <div class="d-flex justify-content-center mb-2">
                 <button id="prevCard" class="btn btn-sm btn-outline-primary me-2">Prev</button>
                 <button id="shuffleCards" class="btn btn-sm btn-outline-secondary me-2">Shuffle</button>
                 <button id="nextCard" class="btn btn-sm btn-outline-primary">Next</button>
               </div>
               <div id="flashcardContainer" class="d-flex flex-wrap justify-content-center">`;
      data.flashcards.forEach((card, idx) => {
        const color = card.color || '#fff';
        const front = `<div class="flashcard-front" style="background:${color};display:flex;align-items:center;justify-content:center;font-size:1.2em;"><strong>${escapeHtml(card.term)}</strong></div>`;
        const back = `<div class="flashcard-back" style="background:#fff;display:flex;align-items:center;justify-content:center;font-size:1.1em;">${escapeHtml(card.definition)}</div>`;
        const display = idx === 0 ? '' : 'style="display:none;"';
        html += `<div class="flashcard" data-idx="${idx}" ${display}>
                   <div class="flashcard-inner">
                     ${front}
                     ${back}
                   </div>
                 </div>`;
      });
      html += `</div></div>`;
    }
    $result.html(html);
    // ensure chat is aware
    appendChat('bot', 'File processed. Summary and study materials are available in the Results area.');
  }

  // Chat send with typing animation
  function sendChat() {
    const q = $chatInput.val().trim();
    if (!q) return;
    appendChat('user', escapeHtml(q));
    $chatInput.val('');
    persistLocalHistory(`Q: ${q}`);
    // Show typing indicator
    const typingEl = $(`<div class="chat-message bot-message typing">Typing...</div>`);
    $chatContainer.append(typingEl);
    $chatContainer.scrollTop($chatContainer[0].scrollHeight);
    $.ajax({
      url: '/chat',
      type: 'POST',
      contentType: 'application/json',
      data: JSON.stringify({question: q}),
      success: function (res) {
        typingEl.remove();
        appendChat('bot', escapeHtml(res.answer));
        persistLocalHistory(`A: ${res.answer}`);
        loadHistory();
      },
      error: function () {
        typingEl.remove();
        appendChat('bot', 'Sorry — unable to get a response right now.');
      }
    });
  }

  $sendBtn.on('click', sendChat);
  $chatInput.on('keypress', function (e) {
    if (e.which === 13) sendChat();
  });

  // Clear local only history
  $('#clearLocal').on('click', function () {
    if (!confirm('Clear local stored history? This does not affect server session history.')) return;
    localStorage.removeItem(HISTORY_KEY);
    loadHistory();
  });

  // initial load
  loadHistory();

  // Recreate flashcard flipping behaviour (for tap on mobile) - click to flip
  // Use event delegation because flashcards are rendered dynamically
  $result.on('click', '.flashcard', function () {
    // toggle rotate manually for mobile tap
    const inner = $(this).find('.flashcard-inner');
    if (inner.css('transform') === 'none' || inner.css('transform') === '') {
      inner.css('transform', 'rotateY(180deg)');
    } else {
      inner.css('transform', '');
    }
  });

  // Flashcard navigation
  let currentCardIdx = 0;
  let flashcards = [];

  $result.on('click', '#nextCard', function () {
    if (flashcards.length === 0) return;
    $('.flashcard').hide();
    currentCardIdx = (currentCardIdx + 1) % flashcards.length;
    $(`.flashcard[data-idx="${currentCardIdx}"]`).show();
  });

  $result.on('click', '#prevCard', function () {
    if (flashcards.length === 0) return;
    $('.flashcard').hide();
    currentCardIdx = (currentCardIdx - 1 + flashcards.length) % flashcards.length;
    $(`.flashcard[data-idx="${currentCardIdx}"]`).show();
  });

  $result.on('click', '#shuffleCards', function () {
    if (flashcards.length === 0) return;
    // Shuffle array
    for (let i = flashcards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [flashcards[i], flashcards[j]] = [flashcards[j], flashcards[i]];
    }
    // Re-render
    renderFlashcards(flashcards);
    currentCardIdx = 0;
    $('.flashcard').hide();
    $(`.flashcard[data-idx="0"]`).show();
  });

  function renderFlashcards(cards) {
    let html = '';
    cards.forEach((card, idx) => {
      const color = card.color || '#fff';
      const front = `<div class="flashcard-front" style="background:${color};display:flex;align-items:center;justify-content:center;font-size:1.2em;"><strong>${escapeHtml(card.term)}</strong></div>`;
      const back = `<div class="flashcard-back" style="background:#fff;display:flex;align-items:center;justify-content:center;font-size:1.1em;">${escapeHtml(card.definition)}</div>`;
      const display = idx === 0 ? '' : 'style="display:none;"';
      html += `<div class="flashcard" data-idx="${idx}" ${display}>
                 <div class="flashcard-inner">
                   ${front}
                   ${back}
                 </div>
               </div>`;
    });
    $('#flashcardContainer').html(html);
  }

  // Update renderResult to set flashcards
  const originalRenderResult = renderResult;
  renderResult = function(data) {
    originalRenderResult(data);
    if (data.flashcards) {
      flashcards = data.flashcards;
      currentCardIdx = 0;
    }
  };

  // Store qa data globally for option clicks
  let qaData = [];

  // Update renderResult to store qa data
  const originalRenderResult2 = renderResult;
  renderResult = function(data) {
    originalRenderResult2(data);
    if (data.qa) {
      qaData = data.qa;
    }
  };

  // Handle Q&A option clicks
  $result.on('click', '.option-btn', function() {
    const $btn = $(this);
    const qaIdx = $btn.closest('.options').data('qa-idx');
    const optIdx = $btn.data('opt-idx');
    const correct = qaData[qaIdx].correct;
    const $feedback = $(`#feedback-${qaIdx}`);
    $btn.siblings('.option-btn').prop('disabled', true);
    if (optIdx === correct) {
      $btn.removeClass('btn-outline-primary').addClass('btn-success');
      $feedback.html('<span class="text-success">Correct!</span>').show();
    } else {
      $btn.removeClass('btn-outline-primary').addClass('btn-danger');
      $feedback.html('<span class="text-danger">Incorrect.</span>').show();
    }
  });


  // small helper: convert initial server-provided HTML safe content, but ensure clickable flip elements structure
  // (no action needed; flashcards are built in renderResult)

});
