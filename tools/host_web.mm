// SPDX-License-Identifier: GPL-2.0-or-later
// WebKit draws directly in the Win32 client rectangle. The browser is
// isolated from guest memory, the Mac's other browsers and local files.
#include "host_web.h"
#include <SDL_syswm.h>
#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <WebKit/WebKit.h>
#import <ImageIO/ImageIO.h>

static NSString *const Home = @"https://duckduckgo.com/";
static bool WebURL(NSURL *url)
{
    NSString *scheme = url.scheme.lowercaseString;
    return url.host.length && ([scheme isEqualToString:@"https"] || [scheme isEqualToString:@"http"]);
}
static NSURL *ImageURL(id value)
{
    if (![value isKindOfClass:NSString.class] || ![value length]) return nil;
    NSURL *url = [NSURL URLWithString:value];
    return WebURL(url) || [url.scheme isEqual:@"blob"] || [url.scheme isEqual:@"data"] ? url : nil;
}

// WebKit's built-in Download Image menu item skips WKNavigationDelegate.
// Capture the selected image in an isolated script world, including in frames.
@interface NeoImageSelection : NSObject <WKScriptMessageHandler>
@property(nonatomic) NSURL *url;
@property(nonatomic, copy) NSString *preview;
@end
@implementation NeoImageSelection
- (void)userContentController:(WKUserContentController *)controller didReceiveScriptMessage:(WKScriptMessage *)message
{
    NSDictionary *selection = [message.body isKindOfClass:NSDictionary.class] ? message.body : nil;
    self.url = ImageURL(selection[@"src"]);
    self.preview = message.frameInfo.mainFrame ? selection[@"preview"] : nil;
}
@end

@interface NeoWebView : NSView <WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate>
@property(nonatomic, copy) NSString *drive;
@property(nonatomic) NSMapTable<WKDownload *, NSArray *> *downloads;
@property(nonatomic) NeoImageSelection *selection;
@property(nonatomic) NSHashTable<WKDownload *> *manualDownloads;
@property(nonatomic) WKWebView *page;
@property(nonatomic) NSTextField *address;
@property(nonatomic) NSTextField *status;
@property(nonatomic) NSButton *back, *forward, *reload, *home, *go, *save, *pictures;
@property(nonatomic) BOOL active;
@property(nonatomic) NSBezierPath *visibleArea;
@property(nonatomic) id monitor;
@end

@implementation NeoWebView
- (NSButton *)button:(NSString *)title action:(SEL)selector
{
    NSButton *b = [NSButton buttonWithTitle:title target:self action:selector];
    b.bezelStyle = NSBezelStyleSmallSquare;
    b.font = [NSFont systemFontOfSize:12];
    [self addSubview:b];
    return b;
}
- (instancetype)initWithFrame:(NSRect)frame
{
    if (!(self = [super initWithFrame:frame])) return nil;
    _downloads = [NSMapTable strongToStrongObjectsMapTable];
    self.wantsLayer = YES;
    self.appearance = [NSAppearance appearanceNamed:NSAppearanceNameAqua];
    self.layer.backgroundColor = [NSColor colorWithWhite:0.79 alpha:1].CGColor;
    _back = [self button:@"Back" action:@selector(backPage:)];
    _forward = [self button:@"Forward" action:@selector(nextPage:)];
    _reload = [self button:@"Reload" action:@selector(refresh:)];
    _home = [self button:@"Home" action:@selector(homePage:)];
    _go = [self button:@"Go" action:@selector(navigate:)];
    _save = [self button:@"Save Picture" action:@selector(saveCurrentPicture:)];
    _save.toolTip = @"Save the main picture on this page to My Pictures (⌘S)";
    _pictures = [self button:@"My Pictures" action:@selector(openPictures:)];
    _pictures.toolTip = @"Open My Pictures in Windows Explorer";
    _address = [[NSTextField alloc] init];
    _address.placeholderString = @"Search or enter an address";
    _address.font = [NSFont systemFontOfSize:13];
    _address.target = self;
    _address.action = @selector(navigate:);
    _address.cell.scrollable = YES;
    _address.cell.wraps = NO;
    [self addSubview:_address];
    _status = [NSTextField labelWithString:@"Neo Web  •  WebKit"];
    _status.font = [NSFont systemFontOfSize:11];
    _status.lineBreakMode = NSLineBreakByTruncatingTail;
    [self addSubview:_status];
    WKWebViewConfiguration *config = [WKWebViewConfiguration new];
    _manualDownloads = [NSHashTable weakObjectsHashTable];
    _selection = [NeoImageSelection new];
    WKContentWorld *world = WKContentWorld.defaultClientWorld;
    [config.userContentController addScriptMessageHandler:_selection contentWorld:world name:@"neoImage"];
    // Wallhaven places a link on top of the thumbnail. Keep the detail
    // path rather than saving the low-resolution thumbnail under it.
    NSString *script = @R"JS(
        addEventListener('contextmenu', e => {
            if (!e.isTrusted) return;
            const path = e.composedPath();
            const img = path.find(n => n instanceof HTMLImageElement);
            const link = path.find(n => n instanceof HTMLAnchorElement);
            const selection = {src: img ? img.currentSrc || img.src : ''};
            if (location.origin === 'https://wallhaven.cc' && link?.origin === location.origin &&
                /^\/w\/[a-z0-9]+$/.test(link.pathname)) selection.preview = link.pathname;
            webkit.messageHandlers.neoImage.postMessage(selection);
        }, true);
    )JS";
    [config.userContentController addUserScript:[[WKUserScript alloc] initWithSource:script
        injectionTime:WKUserScriptInjectionTimeAtDocumentStart forMainFrameOnly:NO inContentWorld:world]];
    [NSNotificationCenter.defaultCenter addObserver:self selector:@selector(menuOpened:)
        name:NSMenuDidBeginTrackingNotification object:nil];
    config.websiteDataStore = [WKWebsiteDataStore nonPersistentDataStore];
    config.preferences.javaScriptCanOpenWindowsAutomatically = NO;
    _page = [[WKWebView alloc] initWithFrame:NSZeroRect configuration:config];
    _page.navigationDelegate = self;
    _page.UIDelegate = self;
    _page.allowsBackForwardNavigationGestures = YES;
    [self addSubview:_page];
    __weak NeoWebView *weakSelf = self;
    _monitor = [NSEvent addLocalMonitorForEventsMatchingMask:NSEventMaskKeyDown handler:^NSEvent *(NSEvent *e) {
        NeoWebView *v = weakSelf;
        if (!v.active || v.hidden || e.window != v.window ||
            !(e.modifierFlags & (NSEventModifierFlagCommand | NSEventModifierFlagControl))) return e;
        NSString *key = e.charactersIgnoringModifiers.lowercaseString;
        NSEventModifierFlags mods = e.modifierFlags & (NSEventModifierFlagCommand | NSEventModifierFlagControl |
                                                       NSEventModifierFlagOption | NSEventModifierFlagShift);
        if ([key isEqual:@"s"] && (mods == NSEventModifierFlagCommand || mods == NSEventModifierFlagControl))
            [v saveCurrentPicture:nil];
        else if ([key isEqual:@"l"]) [v.address selectText:nil];
        else if ([key isEqual:@"r"]) [v.page reload];
        else if ([key isEqual:@"["]) [v.page goBack];
        else if ([key isEqual:@"]"]) [v.page goForward];
        else if ([key isEqual:@"a"]) [NSApp sendAction:@selector(selectAll:) to:nil from:v];
        else if ([key isEqual:@"v"]) [NSApp sendAction:@selector(paste:) to:nil from:v];
        else if ([key isEqual:@"c"]) [NSApp sendAction:@selector(copy:) to:nil from:v];
        else if ([key isEqual:@"x"]) [NSApp sendAction:@selector(cut:) to:nil from:v];
        else return e;
        return nil;
    }];
    [self homePage:nil];
    return self;
}
- (void)dealloc
{
    [NSNotificationCenter.defaultCenter removeObserver:self];
    if (_monitor) [NSEvent removeMonitor:_monitor];
    for (WKDownload *download in _downloads.keyEnumerator.allObjects) {
        download.delegate = nil;
        [download cancel:nil];
        [self removeDownload:download];
    }
}
- (void)layout
{
    [super layout];
    CGFloat w = self.bounds.size.width, h = self.bounds.size.height;
    CGFloat top = h-27;
    _back.frame = NSMakeRect(4, top, 46, 23);
    _forward.frame = NSMakeRect(51, top, 62, 23);
    _reload.frame = NSMakeRect(114, top, 54, 23);
    _home.frame = NSMakeRect(169, top, 48, 23);
    _address.frame = NSMakeRect(221, top, MAX(1,w-267), 23);
    _go.frame = NSMakeRect(w-42, top, 38, 23);
    _save.frame = NSMakeRect(w-187, 3, 91, 22);
    _pictures.frame = NSMakeRect(w-95, 3, 91, 22);
    _status.frame = NSMakeRect(6, 6, MAX(1,w-197), 15);
    _page.frame = NSMakeRect(0, 28, w, MAX(1,h-59));
}
- (NSView *)hitTest:(NSPoint)point
{
    if (!self.active || ![_visibleArea containsPoint:[self convertPoint:point fromView:self.superview]]) return nil;
    return [super hitTest:point];
}
- (void)backPage:(id)sender { [_page goBack]; }
- (void)nextPage:(id)sender { [_page goForward]; }
- (void)refresh:(id)sender { if (_page.loading) [_page stopLoading]; else [_page reload]; }
- (void)homePage:(id)sender { [_page loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:Home]]]; }
- (void)navigate:(id)sender
{
    NSString *text = [_address.stringValue stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
    if (!text.length) return;
    NSURL *url = [NSURL URLWithString:text];
    if (!url.scheme.length && [text containsString:@"."] && ![text containsString:@" "])
        url = [NSURL URLWithString:[@"https://" stringByAppendingString:text]];
    if (!WebURL(url)) {
        if ([text containsString:@"://"]) { _status.stringValue = @"Enter an HTTP or HTTPS address."; return; }
        NSURLComponents *search = [NSURLComponents componentsWithString:Home];
        search.queryItems = @[[NSURLQueryItem queryItemWithName:@"q" value:text]];
        url = search.URL;
    }
    [self.window makeFirstResponder:_page];
    [_page loadRequest:[NSURLRequest requestWithURL:url]];
}
- (void)webView:(WKWebView *)web decidePolicyForNavigationAction:(WKNavigationAction *)action
    decisionHandler:(void (^)(WKNavigationActionPolicy))reply
{
    if (action.shouldPerformDownload) {
        NSURL *url = action.request.URL;
        BOOL valid = WebURL(url) || [url.scheme isEqual:@"blob"] || [url.scheme isEqual:@"data"];
        reply(valid ? WKNavigationActionPolicyDownload : WKNavigationActionPolicyCancel);
        return;
    }
    if (action.targetFrame && !action.targetFrame.mainFrame) { reply(WKNavigationActionPolicyAllow); return; }
    reply(WebURL(action.request.URL) ? WKNavigationActionPolicyAllow : WKNavigationActionPolicyCancel);
}
- (WKWebView *)webView:(WKWebView *)web createWebViewWithConfiguration:(WKWebViewConfiguration *)config
    forNavigationAction:(WKNavigationAction *)action windowFeatures:(WKWindowFeatures *)features
{
    if (!action.targetFrame && WebURL(action.request.URL)) [web loadRequest:action.request];
    return nil;
}
- (void)webView:(WKWebView *)web decidePolicyForNavigationResponse:(WKNavigationResponse *)response
    decisionHandler:(void (^)(WKNavigationResponsePolicy))reply
{
    NSString *disposition = nil;
    if ([response.response isKindOfClass:NSHTTPURLResponse.class])
        disposition = [(NSHTTPURLResponse *)response.response valueForHTTPHeaderField:@"Content-Disposition"];
    BOOL attachment = [disposition.lowercaseString hasPrefix:@"attachment"];
    reply(attachment || !response.canShowMIMEType ? WKNavigationResponsePolicyDownload : WKNavigationResponsePolicyAllow);
}
- (void)webView:(WKWebView *)web navigationAction:(WKNavigationAction *)action didBecomeDownload:(WKDownload *)download
{
    download.delegate = self;
}
- (void)webView:(WKWebView *)web navigationResponse:(WKNavigationResponse *)response didBecomeDownload:(WKDownload *)download
{
    download.delegate = self;
}
- (void)menuOpened:(NSNotification *)notice
{
    if (!self.active || self.hidden || !self.window.isKeyWindow) return;
    for (NSMenuItem *item in [(NSMenu *)notice.object itemArray]) {
        if ([item.identifier isEqual:@"WKMenuItemIdentifierDownloadImage"]) {
            item.title = @"Save Image to My Pictures";
            item.target = self;
            item.action = @selector(downloadImage:);
        } else if (_selection.preview && [item.identifier isEqual:@"WKMenuItemIdentifierDownloadLinkedFile"]) {
            item.title = @"Save Full Picture to My Pictures";
            item.target = self;
            item.action = @selector(downloadPreview:);
        }
    }
}
- (void)openPictures:(id)sender
{
    HostWeb::OpenPictures();
}
- (void)saveCurrentPicture:(id)sender
{
    // A standalone image or a detail page has one prominent picture.
    // Never guess between similarly sized pictures on a gallery page.
    NSString *script = @R"JS(
        const wallpaper = document.querySelector('img#wallpaper');
        if (wallpaper) return wallpaper.currentSrc || wallpaper.src;
        const pictures = [];
        for (const img of document.images) {
            if (!img.naturalWidth || !img.naturalHeight) continue;
            const r = img.getBoundingClientRect();
            const width = Math.min(innerWidth, r.right) - Math.max(0, r.left);
            const height = Math.min(innerHeight, r.bottom) - Math.max(0, r.top);
            if (width <= 0 || height <= 0 || getComputedStyle(img).visibility !== 'visible') continue;
            if (document.images.length > 1 && (width < 80 || height < 80)) continue;
            pictures.push({area: width * height, src: img.currentSrc || img.src});
        }
        pictures.sort((a,b) => b.area - a.area);
        if (!pictures.length || (pictures[1] && pictures[0].area < 2 * pictures[1].area)) return '';
        return pictures[0].src;
    )JS";
    [self resolvePicture:script arguments:@{}];
}
- (void)downloadPreview:(id)sender
{
    NSString *preview = _selection.preview;
    _selection.preview = nil;
    if (!preview) { _status.stringValue = @"Open the wallpaper and select Save Picture."; return; }
    // Resolve the original from the same-origin detail page. A thumbnail
    // may be JPEG even when the original is PNG. Don't guess the extension.
    NSString *script = @R"JS(
        if (location.origin !== 'https://wallhaven.cc' || !/^\/w\/[a-z0-9]+$/.test(path)) return '';
        const response = await fetch(path, {mode:'same-origin', redirect:'error'});
        if (!response.ok) return '';
        const page = new DOMParser().parseFromString(await response.text(), 'text/html');
        const img = page.querySelector('img#wallpaper');
        if (!img || img.dataset.wallpaperId !== path.slice(3)) return '';
        const url = new URL(img.getAttribute('src'), response.url);
        return url.origin === 'https://w.wallhaven.cc' && url.pathname.startsWith('/full/') ? url.href : '';
    )JS";
    [self resolvePicture:script arguments:@{@"path":preview}];
}
- (void)resolvePicture:(NSString *)script arguments:(NSDictionary *)arguments
{
    _status.stringValue = @"Finding picture…";
    [_page callAsyncJavaScript:script arguments:arguments inFrame:nil inContentWorld:WKContentWorld.defaultClientWorld
        completionHandler:^(id result, NSError *error) {
            NSURL *url = ImageURL(result);
            if (url) [self downloadURL:url];
            else self.status.stringValue = @"Open a picture first, or right-click the picture you want to save.";
        }];
}
- (void)downloadImage:(id)sender
{
    NSURL *url = _selection.url;
    _selection.url = nil;
    if (!url) { _status.stringValue = @"Open the image and select Save Picture."; return; }
    [self downloadURL:url];
}
- (void)downloadURL:(NSURL *)url
{
    _status.stringValue = @"Saving image…";
    [_page startDownloadUsingRequest:[NSURLRequest requestWithURL:url] completionHandler:^(WKDownload *download) {
        [self.manualDownloads addObject:download];
        download.delegate = self;
    }];
}
- (void)download:(WKDownload *)download decideDestinationUsingResponse:(NSURLResponse *)response
    suggestedFilename:(NSString *)name completionHandler:(void (^)(NSURL *))reply
{
    if (!_drive.length) { _status.stringValue = @"No writable Windows drive."; reply(nil); return; }
    if (@available(macOS 15.2, *)) {
        if (!download.userInitiated && ![_manualDownloads containsObject:download]) { _status.stringValue = @"Automatic download blocked."; reply(nil); return; }
    }
    NSString *mime = response.MIMEType.lowercaseString;
    if (![mime hasPrefix:@"image/"] && ![mime isEqual:@"application/octet-stream"]) {
        _status.stringValue = @"Neo Web can only save images.";
        reply(nil);
        return;
    }
    // Stage outside the guest. Never use a server-provided path or extension.
    NSURL *folder = [NSURL fileURLWithPath:[NSTemporaryDirectory() stringByAppendingPathComponent:NSUUID.UUID.UUIDString]
                               isDirectory:YES];
    NSError *error = nil;
    if (![NSFileManager.defaultManager createDirectoryAtURL:folder withIntermediateDirectories:NO attributes:nil error:&error]) {
        _status.stringValue = error.localizedDescription;
        reply(nil);
        return;
    }
    NSURL *file = [folder URLByAppendingPathComponent:@"image"];
    [_downloads setObject:@[file, name.lastPathComponent.stringByDeletingPathExtension ?: @""] forKey:download];
    _status.stringValue = @"Saving image…";
    reply(file);
}
- (void)downloadDidFinish:(WKDownload *)download
{
    NSArray *item = [_downloads objectForKey:download];
    if (!item) return;
    NSURL *file = item[0];
    CGImageSourceRef source = CGImageSourceCreateWithURL((__bridge CFURLRef)file, nullptr);
    NSString *type = source ? (__bridge NSString *)CGImageSourceGetType(source) : nil;
    NSDictionary *extensions = @{@"public.jpeg":@"jpg", @"public.png":@"png", @"com.compuserve.gif":@"gif",
                                 @"com.microsoft.bmp":@"bmp", @"public.tiff":@"tif", @"org.webmproject.webp":@"webp",
                                 @"public.avif":@"avif", @"public.heic":@"heic", @"com.microsoft.ico":@"ico"};
    NSString *ext = type && CGImageSourceGetCount(source) ? extensions[type] : nil;
    if (source) CFRelease(source);
    if (ext) [self saveImage:file name:item[1] extension:ext];
    else _status.stringValue = @"Not a supported image. Nothing saved.";
    [self removeDownload:download];
}
- (void)saveImage:(NSURL *)file name:(NSString *)name extension:(NSString *)ext
{
    NSFileManager *fm = NSFileManager.defaultManager;
    NSString *folder = [_drive stringByAppendingPathComponent:@"My Documents/My Pictures"];
    NSError *error = nil;
    if (![folder.stringByResolvingSymlinksInPath isEqual:folder] ||
        ![fm createDirectoryAtPath:folder withIntermediateDirectories:YES attributes:nil error:&error]) {
        _status.stringValue = @"Cannot open My Documents\\My Pictures.";
        return;
    }
    NSCharacterSet *allowed = [NSCharacterSet characterSetWithCharactersInString:
        @"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -_"];
    NSString *stem = [[name componentsSeparatedByCharactersInSet:allowed.invertedSet] componentsJoinedByString:@"_"];
    stem = [stem stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
    if (stem.length > 100) stem = [stem substringToIndex:100];
    if (!stem.length || [stem rangeOfString:@"^(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])$"
                                    options:NSRegularExpressionSearch|NSCaseInsensitiveSearch].location != NSNotFound) stem = @"Image";
    for (unsigned n=1; n<=999; ++n) {
        NSString *base = n==1 ? stem : [NSString stringWithFormat:@"%@ (%u)", stem, n];
        NSString *leaf = [base stringByAppendingPathExtension:ext];
        NSURL *dest = [NSURL fileURLWithPath:[folder stringByAppendingPathComponent:leaf]];
        if ([fm copyItemAtURL:file toURL:dest error:&error]) {
            NSString *guest = [NSString stringWithFormat:@"%s\\%@", HostWeb::Pictures, leaf];
            if (HostWeb::PictureSaved(guest.UTF8String))
                _status.stringValue = [@"Saved to " stringByAppendingString:guest];
            else
                _status.stringValue = @"Copied image, but Windows could not locate it. Reopen My Pictures.";
            return;
        }
        if (error.code != NSFileWriteFileExistsError) break;
    }
    _status.stringValue = error.localizedDescription ?: @"Cannot save image.";
}
- (void)removeDownload:(WKDownload *)download
{
    NSURL *file = [_downloads objectForKey:download].firstObject;
    if (file) [NSFileManager.defaultManager removeItemAtURL:file.URLByDeletingLastPathComponent error:nullptr];
    [_downloads removeObjectForKey:download];
}
- (void)download:(WKDownload *)download didFailWithError:(NSError *)error resumeData:(NSData *)data
{
    if ([_downloads objectForKey:download] || error.code != NSURLErrorCancelled) _status.stringValue = error.localizedDescription;
    [self removeDownload:download];
}

- (void)update:(NSString *)message
{
    _back.enabled = _page.canGoBack;
    _forward.enabled = _page.canGoForward;
    _reload.title = _page.loading ? @"Stop" : @"Reload";
    if (!_address.currentEditor && _page.URL) _address.stringValue = _page.URL.absoluteString;
    _status.stringValue = message;
}
- (void)webView:(WKWebView *)web didStartProvisionalNavigation:(WKNavigation *)nav
{
    _selection.url = nil;
    _selection.preview = nil;
    [self update:@"Connecting…"];
}
- (void)webView:(WKWebView *)web didCommitNavigation:(WKNavigation *)nav { [self update:@"Loading…"]; }
- (void)webView:(WKWebView *)web didFinishNavigation:(WKNavigation *)nav
{
    [self update:[@"WebKit   |   " stringByAppendingString:web.title ?: @"Done"]];
    printf("Neo Web: page loaded, viewport %.0fx%.0f\n", web.bounds.size.width, web.bounds.size.height);
    fflush(stdout);
}
- (void)webView:(WKWebView *)web didFailProvisionalNavigation:(WKNavigation *)nav withError:(NSError *)error
{
    [self update:error.localizedDescription];
}
- (void)webView:(WKWebView *)web didFailNavigation:(WKNavigation *)nav withError:(NSError *)error
{
    [self update:error.localizedDescription];
}
- (void)webViewWebContentProcessDidTerminate:(WKWebView *)web { [self update:@"Page stopped. Select Reload to try again."]; }
@end

namespace HostWeb
{
static NeoWebView *view;
static Placement last;
static bool suspendedTextInput;
static NSRect Rect(SDL_Rect r, NSView *root)
{
    return NSMakeRect(r.x, root.flipped ? r.y : root.bounds.size.height-r.y-r.h, r.w, r.h);
}
void Present(SDL_Window *window, const Placement &p, const char *drive)
{
    if (!view && !p.hwnd) return;
    @autoreleasepool {
        // SDL's Cocoa IME interprets keystrokes before AppKit dispatches them
        // to the first responder. Let the native text field or WKWebView be
        // the only text input client while the browser has keyboard focus.
        const bool focused = p.hwnd && p.count && p.active;
        if (focused && !suspendedTextInput && SDL_IsTextInputActive()) {
            SDL_StopTextInput();
            suspendedTextInput = true;
        } else if (!focused && suspendedTextInput) {
            SDL_StartTextInput();
            suspendedTextInput = false;
        }
        if (view.active && (!p.count || p.hwnd != last.hwnd)) {
            [view.window makeFirstResponder:view.window.contentView];
            view.active = NO;
        }
        if (view && p.hwnd != last.hwnd) {
            [view.page stopLoading];
            [view removeFromSuperview];
            view = nil;
            last = {};
        }
        if (!p.hwnd) return;
        if (!p.count) {
            view.hidden = YES;
            last = p;
            return;
        }
        SDL_SysWMinfo info;
        SDL_VERSION(&info.version);
        if (!SDL_GetWindowWMInfo(window, &info) || info.subsystem != SDL_SYSWM_COCOA) return;
        NSWindow *native = info.info.cocoa.window;
        NSView *root = native.contentView;
        if (!root) return;
        NSRect frame = Rect(p.client, root);
        if (!view) {
            view = [[NeoWebView alloc] initWithFrame:frame];
            if (drive && *drive) view.drive = [NSString stringWithUTF8String:drive];
        }
        if (view.superview != root) [root addSubview:view positioned:NSWindowAbove relativeTo:nil];
        if (!NSEqualRects(view.frame,frame) || p.count != last.count ||
            memcmp(last.visible,p.visible,p.count*sizeof(SDL_Rect))) {
            view.frame = frame;
            view.needsLayout = YES;
            NSBezierPath *area = [NSBezierPath bezierPath];
            CGMutablePathRef clip = CGPathCreateMutable();
            for (unsigned i=0; i<p.count; ++i) {
                NSRect r = [view convertRect:Rect(p.visible[i],root) fromView:root];
                [area appendBezierPathWithRect:r];
                CGPathAddRect(clip, nullptr, r);
            }
            view.visibleArea = area;
            CAShapeLayer *mask = [CAShapeLayer layer];
            mask.path = clip;
            CGPathRelease(clip);
            view.layer.mask = mask;
        }
        view.hidden = NO;
        view.active = p.active;
        if (p.active && (!last.active || !last.count)) [native makeFirstResponder:view.page];
        else if (!p.active && last.active) [native makeFirstResponder:root];
        last = p;
    }
}
bool Pointer()
{
    if (!view || !view.active || view.hidden || !view.window) return false;
    NSPoint local = [view convertPoint:view.window.mouseLocationOutsideOfEventStream fromView:nil];
    return [view.visibleArea containsPoint:local];
}
bool Focused() { return view && view.active && !view.hidden; }
bool Edit(unsigned key)
{
    if (!Focused()) return false;
    SEL command = key=='C' ? @selector(copy:) : key=='V' ? @selector(paste:) : key=='X' ? @selector(cut:) : @selector(selectAll:);
    return [NSApp sendAction:command to:nil from:view];
}
}
