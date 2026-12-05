"""Load a conversion profile with either supported OpenCC binding."""


def make_converter(cfg):
    import opencc

    try:
        return opencc.OpenCC(cfg)
    except FileNotFoundError:
        if cfg.endswith('.json'):
            # opencc-python-reimplemented appends the extension itself.
            return opencc.OpenCC(cfg[:-5])
        raise
